import os
import json
import time
import concurrent.futures
from langchain_groq import ChatGroq
from state import AgentState
from schema import EvaluatorSchema, FinalAnalysisSchema
from tools import google_search
from playwright_scraper import run_playwright_linkedin
from prompts import get_llm_baseline_prompt, get_evaluator_prompt, get_final_analysis_prompt

def instantiate_llm():
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0,
        api_key=os.getenv("GROQ_API_KEY")
    )


def serp_api_node(state: AgentState) -> dict:
    company = state["company_name"]
    print(f"[SERP API] Fetching external data for {company}...")

    queries = {
        "revenue_source":      f"What does {company} do primary source of revenue",


        "industry":            f"{company} industry sector",
        "headquarters":        f"{company} headquarters location",
        "annual_revenue":      f"{company} annual revenue USD 2025 2026",


        "corporate_structure": f"{company} subsidiaries and parent company",
        "india_subsidiary":    f"{company} India subsidiary legal entity MCA",

       
        "gcc_india":           f"{company} GCC in India",
        "ops_india":           f"{company} operations in India",
        "capability_india":    f"{company} capability centres in India",

        
        "svc_accenture":       f"{company} Accenture",
        "svc_tcs":             f"{company} TCS",
        "svc_infosys":         f"{company} Infosys",
        "svc_wipro":           f"{company} Wipro",
        "svc_capgemini":       f"{company} Capgemini",
        "svc_hcl":             f"{company} HCL",
        "svc_cognizant":       f"{company} Cognizant",
        "svc_ibm":             f"{company} IBM",

    
        "svc_general":         f"{company} service companies outsourcing partner",

        "hiring_context":      f"{company} hiring software developer QA engineer SDET 2026",
    }

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        future_to_key = {executor.submit(google_search, q): k for k, q in queries.items()}
        for future in concurrent.futures.as_completed(future_to_key):
            k = future_to_key[future]
            try:
                results[k] = future.result()
            except Exception as exc:
                results[k] = f"Error: {exc}"

    serp_raw = "\n\n".join([f"[{k.upper()}]\n{v}" for k, v in results.items()])
    print(f"[SERP API] Done. {len(results)} queries completed in parallel.")

    return {"serp_raw": serp_raw}

def llm_baseline_node(state: AgentState) -> dict:
    company = state["company_name"]
    print(f"[LLM Baseline] Generating baseline knowledge for {company}...")

    prompt = get_llm_baseline_prompt(company)

    llm = instantiate_llm()
    structured_llm = llm.with_structured_output(EvaluatorSchema)
    llm_baseline_raw = None

    for attempt in range(3):
        try:
            if attempt > 0:
                print(f"[LLM Baseline] Retry attempt {attempt + 1}/3...")
                time.sleep(5)  # Rate-limit cooldown

            result = structured_llm.invoke(prompt)
           
            baseline_dict = result.dict()
            llm_baseline_raw = json.dumps(baseline_dict, indent=2)
            break 
        except Exception as e:
            print(f"[LLM Baseline] Error on attempt {attempt + 1}: {e}")

    if llm_baseline_raw is None:
        print("[LLM Baseline] All attempts failed, using empty baseline fallback.")
        llm_baseline_raw = "{}"

    print("[LLM Baseline] Done.")
    return {"llm_baseline_raw": llm_baseline_raw}


#LINKEDIN SCRAPER NODE  

def linkedin_node(state: AgentState) -> dict:
    company = state["company_name"]
    print(f"[LinkedIn] Loading data for {company}...")

   
    subsidiary_name = None
    try:
        baseline = json.loads(state.get("llm_baseline_raw", "{}"))
        india_sub = baseline.get("india_subsidiary", "")
        if india_sub and india_sub.lower() not in ("none", "n/a", "not available", ""):
            subsidiary_name = india_sub
            print(f"[LinkedIn] India subsidiary identified: {subsidiary_name}")
    except Exception:
        pass

    print("[LinkedIn] Running Playwright scraper...")
    results = run_playwright_linkedin(company)

    notes = state.get("notes", "")
    if results.get("notes"):
        notes += f" | {results['notes']}"

    return {
        "total_employees":          results.get("total_employees"),
        "india_employees":          results.get("india_employees"),
        "eng_org":                  results.get("eng_org"),
        "eng_india":                results.get("eng_india"),
        "it_org":                   results.get("it_org"),
        "it_india":                 results.get("it_india"),
        "qa_org":                   results.get("qa_org"),
        "qa_india":                 results.get("qa_india"),
        "hiring_tech_roles":        results.get("hiring_tech_roles", "No"),
        "tech_roles_list":          results.get("tech_roles_list", "N/A"),
        "notes":                    notes,
    }


# EVALUATOR NODE  
def evaluator_node(state: AgentState) -> dict:
    company = state["company_name"]
    print(f"[Evaluator] Cross-referencing all sources for {company}...")

    linkedin_summary = f"""
    LinkedIn Headcounts (verified UI scrape):
    - Total Org Employees : {state.get('total_employees')}
    - India Employees     : {state.get('india_employees')}
    - Engineering Org     : {state.get('eng_org')}
    - Engineering India   : {state.get('eng_india')}
    - IT Org              : {state.get('it_org')}
    - IT India            : {state.get('it_india')}
    - QA/SDET Org         : {state.get('qa_org')}
    - QA/SDET India       : {state.get('qa_india')}
    - Hiring Tech Roles   : {state.get('hiring_tech_roles')}
    - Active Job Titles   : {state.get('tech_roles_list')}
    """

    prompt = get_evaluator_prompt(
        company=company, 
        serp_raw=state.get('serp_raw', 'Not available'), 
        llm_baseline_raw=state.get('llm_baseline_raw', 'Not available'), 
        linkedin_summary=linkedin_summary
    )

    llm = instantiate_llm()
    structured_llm = llm.with_structured_output(EvaluatorSchema)

    try:
        result: EvaluatorSchema = structured_llm.invoke(prompt)

        # ── Enforce gcc_count always matches the actual location list ──────
        if result.gcc_flag == "Yes" and result.gcc_locations not in ("N/A", "", None):
            cities = [c.strip() for c in result.gcc_locations.split(",") if c.strip()]
            gcc_count_actual = str(len(cities))
        elif result.gcc_flag == "No":
            gcc_count_actual = "0"
        else:
            gcc_count_actual = result.gcc_count  

        print(f"[Evaluator] Complete. GCCs: {gcc_count_actual} → {result.gcc_locations}")
        return {
            "parent_company":   result.parent_company,
            "industry":         result.industry,
            "headquarters":     result.headquarters,
            "primary_revenue":  result.primary_revenue,
            "software_flag":    result.software_flag,
            "annual_revenue":   result.annual_revenue,
            "india_subsidiary": result.india_subsidiary,
            "subsidiaries":     result.subsidiaries_list,
            "gcc_flag":         result.gcc_flag,
            "gcc_count":        gcc_count_actual,   # always matches location list
            "gcc_locations":    result.gcc_locations,
            "main_gcc":         result.main_gcc,
            "dev_model":        result.dev_model,
            "service_signals":  result.service_signals,
            "service_companies":result.service_companies,
            "hiring_flag":      result.hiring_flag,
            "tech_roles":       result.tech_roles,
        }
    except Exception as e:
        print(f"[Evaluator] Failed: {e}")
        return {"notes": state.get("notes", "") + f" | Evaluator failed: {e}"}


# FINAL ANALYSIS NODE  
def final_analysis_node(state: AgentState) -> dict:
    company = state["company_name"]
    print(f"[Final Analysis] Computing Eng%, Enterprise Type, Research Notes for {company}...")

    full_dataset = f"""
    Company: {company}
    Col 02 Parent Company        : {state.get('parent_company')}
    Col 03 Industry              : {state.get('industry')}
    Col 04 Headquarters          : {state.get('headquarters')}
    Col 05 Primary Revenue Source : {state.get('primary_revenue')}
    Col 06 Software/Non-Software : {state.get('software_flag')}
    Col 07 Annual Revenue (USD)  : {state.get('annual_revenue')}
    Col 08 India Subsidiary      : {state.get('india_subsidiary')}
    Col 09 Subsidiaries          : {state.get('subsidiaries')}
    Col 10 GCCs in India         : {state.get('gcc_flag')}
    Col 11 Number of GCCs        : {state.get('gcc_count')}
    Col 12 GCC Locations         : {state.get('gcc_locations')}
    Col 13 Main GCC              : {state.get('main_gcc')}
    Col 14 Dev Model             : {state.get('dev_model')}
    Col 15 Service Signals       : {state.get('service_signals')}
    Col 16 Service Companies     : {state.get('service_companies')}
    Col 17 Hiring Flag           : {state.get('hiring_flag')}
    Col 18 Tech Roles Hiring     : {state.get('tech_roles')}
    Col 19 Total Employees (Org) : {state.get('total_employees')}
    Col 20 India Employees       : {state.get('india_employees')}
    Col 21 Engineering Org       : {state.get('eng_org')}
    Col 22 Engineering India     : {state.get('eng_india')}
    Col 23 IT Org                : {state.get('it_org')}
    Col 24 IT India              : {state.get('it_india')}
    Col 25 QA/SDET Org           : {state.get('qa_org')}
    Col 26 QA/SDET India         : {state.get('qa_india')}
    Internal Notes               : {state.get('notes')}
    """

    prompt = get_final_analysis_prompt(company, full_dataset)

    llm = instantiate_llm()
    structured_llm = llm.with_structured_output(FinalAnalysisSchema)

    try:
        result: FinalAnalysisSchema = structured_llm.invoke(prompt)
        print(f"[Final Analysis] Done. Enterprise Type: {result.enterprise_type}")
        return {
            "eng_percent":     result.eng_percent,
            "enterprise_type": result.enterprise_type,
            "research_notes":  result.research_notes,
        }
    except Exception as e:
        print(f"[Final Analysis] Failed: {e}")
        return {"notes": state.get("notes", "") + f" | Final Analysis failed: {e}"}
