def get_llm_baseline_prompt(company: str) -> str:
    return f"""
    You are a B2B company data researcher. Using ONLY your internal training knowledge (no web search),
    generate your best estimate for the following fields about {company}.
    Follow each step in order.
  
    ── STEP 2: Revenue Classification (PRIORITY) ──────────────────────────────
    What does {company} do? What products/services does it sell?
    Determine the PRIMARY source of revenue.
    Then classify:
    - "Software" → the company's CORE business is building and selling software products.
      Example: Autodesk (CAD software), Microsoft (Windows, Office, Azure).
    - "Non-Software" → the company's CORE business is something else entirely and software
      is just a supporting tool. Example: Tokio Marine HCC (insurance premiums), JPMorgan (banking).

    ── STEP 3: Basic Firmographics ─────────────────────────────────────────────
    - Industry (1-2 word category, e.g. "Enterprise Software", "Insurance")
    - Headquarters (City, Country)
    - Annual Revenue in USD (latest available, e.g. "$7.2B" or "$500M")

    ── STEP 4: Corporate Structure ─────────────────────────────────────────────
    - Parent Company: name of parent, or "None" if applicable.
    - India Subsidiary: legal entity name in India (e.g. "Autodesk India Private Limited").
      If none exists, write "None".
    - Subsidiaries & Associated Companies: list 3-5 with country/region.

    ── STEP 5: GCC Check in India ──────────────────────────────────────────────
    Does {company} have GCCs (Global Capability Centres) in India?
    If yes: list ALL known city names, total count, and the main/largest GCC.
    If no: gcc_flag = "No", others = "N/A".

    ── STEP 9: Service & Outsourcing Signals ───────────────────────────────────
    - Does {company} use IT service companies (TCS, Infosys, Wipro, Accenture, Capgemini,
      HCL, Cognizant, IBM)? Which ones?
    - Software Development Model: "In-house" / "Outsourced" / "Mixed"
    - Is {company} actively hiring for technical roles? Which roles?

    ──────────────────────────────────────────────────────────────────────────────
    Return a plain JSON object with these EXACT keys:
    parent_company, industry, headquarters, primary_revenue, software_flag,
    annual_revenue, india_subsidiary, subsidiaries_list, gcc_flag, gcc_count,
    gcc_locations, main_gcc, dev_model, service_signals, service_companies,
    hiring_flag, tech_roles.

    RULES:
    - primary_revenue: brief description (e.g. "Enterprise software licensing", "Insurance premiums")
    - software_flag: EXACTLY "Software" or "Non-Software"
    - gcc_flag: EXACTLY "Yes" or "No"
    - service_signals: EXACTLY "Yes" or "No"
    - hiring_flag: EXACTLY "Yes" or "No"
    """

def get_evaluator_prompt(company: str, serp_raw: str, llm_baseline_raw: str, linkedin_summary: str) -> str:
    return f"""
    You are a Factual Data Evaluator for B2B firmographic research on {company}.
    You have THREE data sources. Follow Steps 2–9 IN ORDER to populate each column.
    Select the single MOST ACCURATE, BEST-EVIDENCED value for each field.

    ═══ SOURCE A — SERP API (Google Search snippets) ═══
    {serp_raw}

    ═══ SOURCE B — LLM Baseline (model training knowledge) ═══
    {llm_baseline_raw}

    ═══ SOURCE C — LinkedIn Headcounts & Jobs (verified UI scrape) ═══
    {linkedin_summary}



    ══════════════════════════════════════════════════════════════════════════════
    STEP 2 — REVENUE CLASSIFICATION (Columns 5-6)
    Determine what {company} does and its PRIMARY source of revenue.
    - primary_revenue: Brief description (e.g. "Enterprise software licensing", "Insurance premiums")
    - software_flag: EXACTLY "Software" if core business is building/selling software.
      EXACTLY "Non-Software" if core business is something else (insurance, banking, manufacturing).
    Rule: If Sources A & B disagree, prefer Source A (SERP) as it reflects current state.

    STEP 3 — BASIC FIRMOGRAPHICS (Columns 3, 4, 7)
    - industry: 1-2 word sector (e.g. "Enterprise Software", "Insurance")
    - headquarters: "City, Country"
    - annual_revenue: USD figure (e.g. "$7.2B"). Prefer most recent fiscal year from SERP.
    Rule: Cross-check industry and headquarters between SERP/LLM and LinkedIn.
    If LinkedIn shows a different industry or headquarters, note mentally for research_notes.

    STEP 4 — CORPORATE STRUCTURE (Columns 2, 8, 9)
    - parent_company: Name of parent, or "None"
    - india_subsidiary: Legal entity name in India (prefer MCA-style name from SERP)
    - subsidiaries_list: All subsidiaries with country/region
    Rule: Prefer source with specific legal entity names. Cross-check across A & B.

    STEP 5 — GCC CHECK IN INDIA (Columns 10-13)
    - gcc_flag: "Yes" or "No"
    - gcc_count: Number of GCCs (count unique cities)
    - gcc_locations: Comma-separated list of ALL cities. MERGE from ALL sources — do NOT drop cities.
    - main_gcc: GCC with highest employee count or most strategic importance
    Rule: Start with Source B cities. SCAN Source A for ANY additional Indian city mentioned
    with "office", "centre", "hub", "expansion", "campus". MERGE all unique cities.
    If LinkedIn India Engineering headcount > 1000, there is likely more than 1 GCC.
    If no GCCs → gcc_flag = "No", others = "N/A".

    STEP 9 — SERVICE COMPANIES & OUTSOURCING (Columns 14-18)
    - dev_model: "In-house" / "Outsourced" / "Mixed"
    - service_signals: "Yes" or "No"
    - service_companies: List names (e.g. "TCS, Infosys") or "None"
    - hiring_flag: "Yes" or "No"
    - tech_roles: Comma-separated job titles or "N/A"
    Rules:
    a) Check Source A (SERP individual service company searches for Accenture, TCS, Infosys, Wipro,
       Capgemini, HCL, Cognizant, IBM) for partnership/outsourcing evidence.
    b) If SERP shows service company partnerships or outsourcing → service_signals = "Yes".
    c) If LinkedIn shows large in-house Engineering team (>30% of headcount) AND no strong
       service signals → dev_model = "In-house".
    d) If both in-house team AND service company signals exist → dev_model = "Mixed".
    e) If service signals are dominant with minimal internal engineering → dev_model = "Outsourced".
    f) If LinkedIn Active Job Titles include tech roles → hiring_flag = "Yes", populate tech_roles.

    ══════════════════════════════════════════════════════════════════════════════
    OUTPUT: Return ONLY a valid JSON object (no markdown fences, no extra text):
    {{
      "parent_company": "...",
      "industry": "...",
      "headquarters": "...",
      "primary_revenue": "...",
      "software_flag": "Software" or "Non-Software",
      "annual_revenue": "...",
      "india_subsidiary": "...",
      "subsidiaries_list": "...",
      "gcc_flag": "Yes" or "No",
      "gcc_count": "...",
      "gcc_locations": "...",
      "main_gcc": "...",
      "dev_model": "In-house" or "Outsourced" or "Mixed",
      "service_signals": "Yes" or "No",
      "service_companies": "...",
      "hiring_flag": "Yes" or "No",
      "tech_roles": "..."
    }}
    """

def get_final_analysis_prompt(company: str, full_dataset: str) -> str:
    return f"""
    Analyze the following COMPLETE dataset for {company}.

    {full_dataset}

    ── STEP 8 (Col 27): Calculate Engineering % ──────────────────────────────
    Formula: (Engineering Count Org-wide / Total Employee Count Org-wide) × 100.
    Round to 1 decimal place. Return as a string like "35.5".
    If Engineering Count or Total Employees is missing/N/A, return "N/A".

    ── STEP 10 (Col 28): Assign Enterprise Type ─────────────────────────────
    Use ONLY these strategic definitions (NOT headcount/revenue size):

    E1 — Fully Outsourced:
      The company has completely outsourced all software development and testing to service
      companies. There is little to no internal engineering team and no significant hiring
      activity for technical roles.
      Signals: High service company presence (Col 15 = "Yes"), very low engineering headcount,
      no or minimal tech hiring (Col 17 = "No").

    E1.1 — Transitioning In-House:
      The company currently outsources but is actively working to bring software development
      back in-house. There is a growing internal engineering team AND active hiring for
      technical roles on LinkedIn.
      Signals: Service company presence confirmed (Col 15 = "Yes"), BUT engineering headcount
      is meaningful AND tech roles are being actively hired for (Col 17 = "Yes").

    E2 — Non-Software Enterprise:
      The company's primary business is NOT software. Revenue comes from another industry such
      as insurance, banking, manufacturing, or retail. They may have a digital/technology
      function but it exists in SUPPORT of the core business, not AS the core business.
      Signal: Col 06 = "Non-Software".

    E3 — Software-First Enterprise:
      The company's primary business IS software. They have a strong internal engineering
      culture and generally prefer to build over buy. However, they remain approachable for
      enterprise platforms like Pega, Salesforce, Mendix, or OutSystems.
      Signal: Col 06 = "Software", strong internal engineering (high Eng %), minimal outsourcing.

    DECISION FLOWCHART:
    1. Check Col 06: Is it "Non-Software"? → E2
    2. Check Col 06: Is it "Software"?
       a. Strong internal engineering + minimal service company signals → E3
       b. Service company signals present + active tech hiring + growing eng team → E1.1
       c. Heavy outsourcing + minimal internal engineering + no tech hiring → E1

    ── STEP 11 (Col 29): Research Notes ──────────────────────────────────────
    This is a DATA QUALITY log. Do NOT write analytical prose.
    For EACH of the following scenarios that applies, write a brief note:

    - Any column where data was MISSING or returned "N/A" or "None"
      (e.g. "India employee count unavailable from LinkedIn")
    - Any CONFLICTING data between sources
      (e.g. "SERP shows HQ in San Jose, LLM baseline shows San Francisco")
    - Any LOW-CONFIDENCE findings
      (e.g. "Revenue figure from 2022, most recent not available")
    - Any ASSUMPTIONS made
      (e.g. "India subsidiary LinkedIn page not found — used parent company page")
    - If GCC count could not be confirmed from multiple sources, note it
    - If service company signals were ambiguous, note it

    Format: Semicolon-separated short statements.
    Example: "India subsidiary LinkedIn page not found — used parent company page;
    Revenue figure from FY2024; GCC count from single source only"

    If everything was clean with no issues, write: "All data verified across multiple sources."

    ──────────────────────────────────────────────────────────────────────────
    Return ONLY a JSON object with keys: eng_percent, enterprise_type, research_notes.
    No markdown, no extra text.
    """
