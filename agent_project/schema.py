from pydantic import BaseModel, Field
from typing import Literal, Optional


class EvaluatorSchema(BaseModel):
    """Output of the Evaluator Node — Columns 1-18 locked in after cross-referencing SERP + LLM."""
    parent_company: str
    industry: str
    headquarters: str
    primary_revenue: str
    software_flag: Literal["Software", "Non-Software"]
    annual_revenue: str
    india_subsidiary: str
    subsidiaries_list: str
    gcc_flag: Literal["Yes", "No"]
    gcc_count: str           # e.g. "2" or "N/A"
    gcc_locations: str       # e.g. "Bengaluru, Pune" or "N/A"
    main_gcc: str            # largest / most mentioned city or "N/A"
    dev_model: Literal["In-house", "Outsourced", "Mixed"]
    service_signals: Literal["Yes", "No"]
    service_companies: str
    hiring_flag: Literal["Yes", "No"]
    tech_roles: str


class FinalAnalysisSchema(BaseModel):
    """Output of the Final Analysis Node — Columns 27-29."""
    eng_percent: str         # e.g. "35.5"
    enterprise_type: Literal["E1", "E1.1", "E2", "E3"]
    research_notes: str      # 2 professional sentences


class FinalRowSchema(BaseModel):
    """Full validated schema for the final JSON / Excel export."""
    company_name: str
    parent_company: str
    industry: str
    headquarters: str
    primary_revenue: str
    software_flag: Literal["Software", "Non-Software"]
    annual_revenue: str
    india_subsidiary: str
    subsidiaries_list: str
    gcc_flag: Literal["Yes", "No"]
    gcc_count: str
    gcc_locations: str
    main_gcc: str
    dev_model: Literal["In-house", "Outsourced", "Mixed"]
    service_signals: Literal["Yes", "No"]
    service_companies: str
    hiring_flag: Literal["Yes", "No"]
    tech_roles: str
    total_employees: str
    india_employees: str
    eng_org: str
    eng_india: str
    it_org: str
    it_india: str
    qa_org: str
    qa_india: str
    eng_percent: str
    enterprise_type: Literal["E1", "E1.1", "E2", "E3"]
    research_notes: str
    notes: str
