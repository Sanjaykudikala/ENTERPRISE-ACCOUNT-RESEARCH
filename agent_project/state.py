from typing import TypedDict, Optional

class AgentState(TypedDict):
    company_name: str

    # ── RAW PARALLEL BRANCH OUTPUTS ─────────────────────────────────────────
    # Each node dumps its raw text blob here; the Evaluator will compare them.
    serp_raw: Optional[str]       # all SERP snippets concatenated
    llm_baseline_raw: Optional[str]  # LLM's own generation without SERP context

    # ── LINKEDIN FIELDS (Playwright / cached JSON) ───────────────────────────
    total_employees: Optional[int]
    india_employees: Optional[int]
    eng_org: Optional[int]
    eng_india: Optional[int]
    it_org: Optional[int]
    it_india: Optional[int]
    qa_org: Optional[int]
    qa_india: Optional[int]
    hiring_tech_roles: Optional[str]  # "Yes" / "No"
    tech_roles_list: Optional[str]    # comma-separated job titles

    # ── EVALUATED / LOCKED COLUMNS 1-18 (output of evaluator_node) ──────────
    parent_company: Optional[str]
    industry: Optional[str]
    headquarters: Optional[str]
    primary_revenue: Optional[str]
    software_flag: Optional[str]      # "Software" / "Non-Software"
    annual_revenue: Optional[str]
    india_subsidiary: Optional[str]
    subsidiaries: Optional[str]
    gcc_flag: Optional[str]           # "Yes" / "No"
    gcc_count: Optional[str]
    gcc_locations: Optional[str]      # all cities comma-separated
    main_gcc: Optional[str]
    dev_model: Optional[str]          # "In-house" / "Outsourced" / "Mixed"
    service_signals: Optional[str]    # "Yes" / "No"
    service_companies: Optional[str]
    hiring_flag: Optional[str]        # "Yes" / "No"
    tech_roles: Optional[str]
    enterprise_type: Optional[str]    # populated later by final_analysis_node

    # ── FINAL ANALYSIS COLUMNS (output of final_analysis_node) ──────────────
    eng_percent: Optional[str]        # e.g. "35.5"
    research_notes: Optional[str]     # 2-sentence professional summary

    # ── CONTROL / LOGGING ────────────────────────────────────────────────────
    notes: str
