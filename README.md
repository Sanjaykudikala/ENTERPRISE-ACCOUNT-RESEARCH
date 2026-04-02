# Enterprise Account Research

An automated B2B research agent pipeline that extracts detailed firmographic data (including headcount, GCC locations, and tech stack signals) using a combination of LangGraph orchestration, Playwright for LinkedIn scraping, and LLMs for reasoning.

## Directory Structure

- `agent_project/`: Contains the LangGraph pipeline and automation scripts.
- `Enterprise Account Research1.docx`: Requirements and documentation.

## Setup Instructions

1. **Install Python 3.9+** and create a virtual environment if needed.
2. **Install requirements:**
   Navigate into the `agent_project` directory and ensure dependencies are installed (e.g. `langgraph`, `playwright`, `pandas`, `openpyxl`, `python-dotenv`).
   ```bash
   pip install -r requirements.txt
   ```
   *(If `requirements.txt` does not exist, manually install the mentioned packages).*
3. **Playwright Setup:**
   Run the following to initialize Playwright browsers:
   ```bash
   playwright install
   ```
4. **Environment Variables:**
   Create a `.env` file in the `agent_project` directory containing required credentials (like LinkedIn details and API keys). Note: The `.env` file is intentionally ignored from version control for security.

## Usage

1. Navigate to the pipeline directory:
   ```bash
   cd agent_project
   ```
2. Run the application:
   ```bash
   python main.py
   ```
3. Enter the target company name or provide it when prompted. The agent will orchestrate browser searches and scraping to generate a compiled report, outputted to an `output.xlsx` file.
