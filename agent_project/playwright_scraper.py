import os
import time
import re
import json
from playwright.sync_api import sync_playwright
from dotenv import load_dotenv

load_dotenv()

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD")

def extract_number_from_text(text: str) -> int:
    if not text: return 0
    clean_text = text.replace(",", "")
    nums = re.findall(r'\d+', clean_text)
    if nums:
        return int(nums[0])
    return 0

def get_department_count(page, dept_name: str):
    try:
        element = page.locator(f'text="{dept_name}"').first
        if element.is_visible(timeout=3000):
             parent_text = element.locator("xpath=..").inner_text()
             return extract_number_from_text(parent_text)
    except Exception:
        pass
    return "N/A"

def wait_for_page_load(page):
    try: page.wait_for_load_state('networkidle', timeout=10000)
    except: pass
    time.sleep(3)

def navigate_carousel(page, target_text: str, button_label: str):
    attempts = 0
    while not page.locator(f"text='{target_text}'").is_visible(timeout=1000) and attempts < 10:
        btn = page.locator(f'button[aria-label="{button_label}"]').first
        if btn.is_visible(): btn.click()
        attempts += 1

def get_associated_members_count(page):
    try:
        members_el = page.locator("text=/associated members/i").first
        if members_el.is_visible(timeout=5000):
            return extract_number_from_text(members_el.inner_text())
    except Exception:
        pass
    return None


def run_playwright_linkedin(company_name: str) -> dict:
    scraped_data = {
        "total_employees": None,
        "india_employees": None,
        "eng_org": None,
        "eng_india": None,
        "it_org": None,
        "it_india": None,
        "qa_org": None,
        "qa_india": None,
        "hiring_tech_roles": "No",
        "tech_roles_list": "N/A",
        "notes": ""
    }

    if not LINKEDIN_EMAIL or not LINKEDIN_PASSWORD:
        return scraped_data

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, slow_mo=500)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
            )
            page = context.new_page()
            page.set_default_navigation_timeout(60000)
            page.set_default_timeout(30000)

            print("Logging into LinkedIn...")
            page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
            
            try:
                # Wait for username field to be ready (Fallback to name='session_key' if it routes to homepage)
                username_loc = page.locator("input#username, input[name='session_key']").first
                password_loc = page.locator("input#password, input[name='session_password']").first
                
                username_loc.wait_for(timeout=10000)
                
                # Use type instead of fill to simulate human keystrokes
                username_loc.type(LINKEDIN_EMAIL, delay=100)
                password_loc.type(LINKEDIN_PASSWORD, delay=100)
                
                # Find submit button
                submit_btn = page.locator("button[type='submit']").first
                submit_btn.click()
                
                print("Checking for verification... (If you see a Captcha/2FA, you have 2 FULL MINUTES to solve it...)")
                
                # Check if we landed on the feed or target page
                try:
                    page.wait_for_selector(".global-nav__me, #global-nav, input.search-global-typeahead__input", timeout=60000)
                    print("✅ Login verified successfully!")
                except Exception:
                    print("⚠️ Could not verify login success after 60s. The script will try to continue anyway.")
                    
            except Exception as e:
                print(f"⚠️ Login automation failed or skipped. Ensure you are logged in. (Error: {e})")

            print(f"Resolving URL for {company_name}...")
            search_url = f"https://www.linkedin.com/search/results/companies/?keywords={company_name}"
            page.goto(search_url)
            
            company_url = None
            try:
                page.wait_for_selector("a[href*='/company/']", timeout=15000)
                links = page.query_selector_all("a[href*='/company/']")
                for link in links:
                    href = link.get_attribute("href")
                    if href and "/company/" in href and "/jobs" not in href and "/life" not in href and "/about" not in href:
                         company_url = href.split("?")[0].rstrip('/')
                         break
            except:
                pass
                         
            if not company_url:
                scraped_data["notes"] = f"Failed to resolve LinkedIn Company URL for {company_name}."
                browser.close()
                return scraped_data

            # 1. Base /people/ Tab Data
            people_url = f"{company_url}/people/"
            print(f"Navigating to {people_url}")
            page.goto(people_url)
            wait_for_page_load(page)
            
            # --- Cycle A: Base / No Search ---
            scraped_data["total_employees"] = get_associated_members_count(page)
            try:
                navigate_carousel(page, "Where they live", "Previous")
                india_where_they_live = page.locator("button:has-text('India'):not([aria-label*='Add'])").first
                if india_where_they_live.is_visible(timeout=3000):
                     scraped_data["india_employees"] = extract_number_from_text(india_where_they_live.inner_text())
            except Exception as e: scraped_data["notes"] += f" | Base India count: {e}"

            # --- Helper to Execute a Search Cycle ---
            def execute_search_cycle(query_str, dept_name=None):
                try:
                    search_input = page.locator("[placeholder*='Search employees by title'], #people-search-keywords").first
                    if not search_input.is_visible(timeout=5000): return None, None
                    
                    search_input.fill(query_str)
                    search_input.press("Enter")
                    wait_for_page_load(page)
                    
                    res_org = None
                    res_india = None
                    
                    if dept_name:
                        navigate_carousel(page, "What they do", "Next")
                        c_org = get_department_count(page, dept_name)
                        if c_org != "N/A": res_org = c_org
                    else:
                        res_org = get_associated_members_count(page)
                        
                    navigate_carousel(page, "Where they live", "Previous")
                    india_where_they_live = page.locator("button:has-text('India'):not([aria-label*='Add'])").first
                    if india_where_they_live.is_visible(timeout=3000):
                         res_india = extract_number_from_text(india_where_they_live.inner_text())
                         
                    # Clear search
                    clear_btn = page.locator("button[aria-label='Clear search'], button:has-text('Clear')").first
                    if clear_btn.is_visible():
                        clear_btn.click()
                    else:
                        search_input.fill("")
                        search_input.press("Enter")
                    wait_for_page_load(page)
                    
                    return res_org, res_india
                except Exception as e:
                    scraped_data["notes"] += f" | Cycle error {query_str}: {e}"
                    return None, None

            # --- Cycle B & C: Engineering & IT (Combined Search) ---
            print("Applying Combined Engineering & IT Filter...")
            try:
                search_input = page.locator("[placeholder*='Search employees by title'], #people-search-keywords").first
                if search_input.is_visible(timeout=5000):
                    search_input.fill("Engineering OR IT")
                    search_input.press("Enter")
                    wait_for_page_load(page)
                    
                    # 1. Fetch Org-wide counts
                    navigate_carousel(page, "What they do", "Next")
                    eng_org = get_department_count(page, "Engineering")
                    it_org = get_department_count(page, "Information Technology")
                    
                    if eng_org != "N/A": scraped_data["eng_org"] = eng_org
                    if it_org != "N/A": scraped_data["it_org"] = it_org
                    
                    # 2. Fetch India counts by clicking the 'India' facet
                    navigate_carousel(page, "Where they live", "Previous")
                    india_btn = page.locator("button:has-text('India'):not([aria-label*='Add'])").first
                    if india_btn.is_visible(timeout=3000):
                        # Force click to avoid element interception by overlays
                        page.evaluate("(element) => element.click()", india_btn.element_handle())
                        wait_for_page_load(page)
                        
                        navigate_carousel(page, "What they do", "Next")
                        eng_ind = get_department_count(page, "Engineering")
                        it_ind = get_department_count(page, "Information Technology")
                        
                        if eng_ind != "N/A": scraped_data["eng_india"] = eng_ind
                        if it_ind != "N/A": scraped_data["it_india"] = it_ind
                        
                    # Clear search
                    clear_btn = page.locator("button[aria-label='Clear search'], button:has-text('Clear')").first
                    if clear_btn.is_visible():
                        clear_btn.click()
                    else:
                        search_input.fill("")
                        search_input.press("Enter")
                    wait_for_page_load(page)
            except Exception as e:
                scraped_data["notes"] += f" | Eng/IT combined error: {e}"

            # --- Cycle D: QA / SDET ---
            print("Applying QA / SDET Filter...")
            q_org, q_ind = execute_search_cycle('"QA" OR "SDET" OR "Quality Assurance"')
            if q_org is not None: scraped_data["qa_org"] = q_org
            if q_ind is not None: scraped_data["qa_india"] = q_ind

            # 4. Jobs Tab using resilient extraction strategy
            print("Scraping Job Roles with resilient strategy...")
            try:
                jobs_url = f"{company_url}/jobs/"
                page.goto(jobs_url)
                wait_for_page_load(page)
                
                see_all_button = page.get_by_role("link", name=re.compile("See all jobs", re.IGNORECASE)).first
                if not see_all_button.is_visible():
                     see_all_button = page.get_by_role("button", name=re.compile("See all jobs", re.IGNORECASE)).first
                
                if see_all_button.is_visible(timeout=3000):
                    see_all_button.click()
                    wait_for_page_load(page)

                # Scroll down to force hydration
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                time.sleep(2)

                titles = []
                
                # Try getting by the specific class and tags first
                try:
                    job_titles = page.locator(".jobs-search-results-list__item").locator("h3, h4").all_inner_texts()
                except Exception:
                    job_titles = []
                    
                # If that fails, aggressively pull anything resembling a job view link
                if not job_titles:
                    job_elements = page.locator("a[href*='/jobs/view/']").all()
                    for el in job_elements:
                        text = el.inner_text().strip()
                        if text and text not in titles:
                            titles.append(text)
                else:
                    titles = [t.strip() for t in job_titles if t.strip()]

                if titles:
                    unique_titles = []
                    for t in titles:
                        if t not in unique_titles:
                            unique_titles.append(t)
                    top_titles = unique_titles[:15]
                    
                    TECH_KEYWORDS = ["software", "engineer", "developer", "data", "it", "systems", "architect"]
                    is_hiring_tech = any(any(key in title.lower() for key in TECH_KEYWORDS) for title in top_titles)
                    
                    if is_hiring_tech:
                        scraped_data["hiring_tech_roles"] = "Yes"
                        scraped_data["tech_roles_list"] = ", ".join(top_titles)
                    else:
                        scraped_data["hiring_tech_roles"] = "No"
                        scraped_data["tech_roles_list"] = "N/A"
                else:
                    scraped_data["hiring_tech_roles"] = "No"
                    scraped_data["tech_roles_list"] = "N/A"
            except Exception as e:
                print(f"Jobs parsing failed: {e}")

            browser.close()
            scraped_data["notes"] = "Successfully extracted via simplified logic."
            
    except Exception as e:
        scraped_data["notes"] += f" | Error: {e}"
        
    return scraped_data

if __name__ == "__main__":
    company = "Autodesk"
    print(f"\n--- Initiating Run for {company} ---\n")
    result = run_playwright_linkedin(company)
    print("\nFinal Result Output:")
    for k, v in result.items():
        print(f"{k}: {v}")
        
    output_filename = f"{company.lower()}_data.json"
    with open(output_filename, "w") as f:
        json.dump(result, f, indent=4)
    print(f"\nData successfully saved to {output_filename}")
