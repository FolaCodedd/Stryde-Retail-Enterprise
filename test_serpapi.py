import requests
import os
from dotenv import load_dotenv
import json

load_dotenv()  # <-- loads the .env file in the same folder

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")

if not SERPAPI_API_KEY:
    raise ValueError("SERPAPI_API_KEY not found in .env")

def test_serpapi(query: str, max_results: int = 1):
    url = "https://serpapi.com/search.json"
    params = {
        "api_key": SERPAPI_API_KEY,
        "engine": "google_shopping",
        "q": query,
        "hl": "en",
        "gl": "ca",
        "location": "Canada",
    }

    print(f"🔍 Sending query to SerpAPI: {query}")
    print("-" * 60)

    resp = requests.get(url, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    items = data.get("shopping_results", [])

    print(f"Found {len(items)} raw shopping items")
    print("-" * 60)

    for i, item in enumerate(items[:max_results]):
        print(f"#{i + 1}")
        print(json.dumps(item, indent=2))
        print("-" * 60)


if __name__ == "__main__":
    test_serpapi("white hoodie men under 100")
