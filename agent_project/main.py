import os
import json
import pandas as pd
from dotenv import load_dotenv
from graph import build_graph

load_dotenv()

COLUMN_MAP = {
    "01_Company Name": "company_name",
    "02_Parent Company": "parent_company",
    "03_Industry": "industry",
    "04_Headquarters Location": "headquarters",
    "05_Primary Revenue Source": "primary_revenue",
    "06_Software or Non-Software": "software_flag",
    "07_Annual Revenue (USD)": "annual_revenue",
    "08_India Subsidiary": "india_subsidiary",
    "09_Subsidiaries & Assoc Companies": "subsidiaries",
    "10_GCCs in India": "gcc_flag",
    "11_Number of GCCs": "gcc_count",
    "12_GCC Locations": "gcc_locations",
    "13_Main GCC in India": "main_gcc",
    "14_Software Development Model": "dev_model",
    "15_Signals of Service Companies": "service_signals",
    "16_Service Companies Identified": "service_companies",
    "17_Hiring for Tech Roles": "hiring_flag",
    "18_Tech Roles Being Hired For": "tech_roles",
    "19_Total Employee Count (Org-wide)": "total_employees",
    "20_Employee Count (India)": "india_employees",
    "21_Engineering Count (Org-wide)": "eng_org",
    "22_Engineering Count (India)": "eng_india",
    "23_IT Count (Org-wide)": "it_org",
    "24_IT Count (India)": "it_india",
    "25_SDET & QA Count (Org-wide)": "qa_org",
    "26_SDET & QA Count (India)": "qa_india",
    "27_Engineering % of Headcount": "eng_percent",
    "28_Enterprise Type": "enterprise_type",
    "29_Research Notes / Comments": "research_notes",
}
def sanitize(val):
    if val is None:
        return "N/A"
    return str(val)

def generate_report(company_name: str):
    print(f"  B2B Research Pipeline — {company_name}")
    app = build_graph()
    initial_state = {"company_name": company_name, "notes": ""}
    final = app.invoke(initial_state)

    row = {col: sanitize(final.get(key)) for col, key in COLUMN_MAP.items()}

    df = pd.DataFrame([row])
    xl_file = "output.xlsx"
    if os.path.exists(xl_file):
        with pd.ExcelWriter(xl_file, mode="a", if_sheet_exists="overlay", engine="openpyxl") as writer:
            start = writer.sheets["Sheet1"].max_row if "Sheet1" in writer.sheets else 0
            df.to_excel(writer, index=False, header=False, startrow=start)
    else:
        df.to_excel(xl_file, index=False)
    print(f"Excel saved → {xl_file}\n")

    return row


if __name__ == "__main__":
    print("============================================================")
    print("               B2B ACCOUNT RESEARCH AGENT                   ")
    print("============================================================")
    company_input = input("\nEnter the target company name: ").strip()
    
    if company_input:
        generate_report(company_input)
    else:
        print("No company name provided. Exiting.")
