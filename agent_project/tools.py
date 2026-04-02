import os
import requests
from dotenv import load_dotenv

load_dotenv()

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")

def google_search(query: str) -> str:
    """Fetch search results directly from SerpAPI using a raw HTTP request."""
    if not SERPAPI_API_KEY:
        return "SerpAPI configuration missing."
        
    params = {
        "engine": "google",
        "q": query,
        "api_key": SERPAPI_API_KEY,
        "num": 5
    }
    
    try:
        response = requests.get("https://serpapi.com/search", params=params)
        response.raise_for_status()
        results = response.json()
        
        snippets = []
        if "organic_results" in results:
            for item in results["organic_results"]:
                 if "snippet" in item:
                      snippets.append(item["snippet"])
                      
        return " | ".join(snippets) if snippets else "No results."
    except Exception as e:
        return f"Error: {str(e)}"
