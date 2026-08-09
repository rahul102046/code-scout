import os
import requests
from dotenv import load_dotenv
import trafilatura

load_dotenv()

SERPER_API_KEY = os.getenv("SERPER_API_KEY")
def web_search(query: str) -> dict:
    """
    Search the web and return the top search results.

    Use this tool once to gather information.
    After receiving the results, analyze them and produce the final answer instead of searching repeatedly.

    Returns:
        {
            "results": [
                {
                    "title": "...",
                    "url": "...",
                    "snippet": "..."
                }
            ]
        }

    On failure:
        {
            "error": "..."
        }
    """

    url = "https://google.serper.dev/search"

    headers = {
        "X-API-KEY": SERPER_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "q": query,
    }

    try:
        response = requests.post(
            url=url,
            headers=headers,
            json=payload,
            timeout=10,
        )
        
        response.raise_for_status()

        data = response.json()

        results = []

        for item in data.get("organic", [])[:5]:
            results.append(
                {
                    "title": item.get("title", ""),
                    "url": item.get("link", ""),
                    "snippet": item.get("snippet", ""),
                }
            )

        return {"results": results}

    except requests.exceptions.RequestException as e:
        return {"error": f"Web search failed: {str(e)}"}

    except ValueError:
        return {"error": "Invalid JSON response from Serper API."}
def web_fetch(url: str) -> dict:
    try:
        response = requests.get(url, timeout=10)

        response.raise_for_status()

        html = response.text

        content = trafilatura.extract(html)

        if content is None:
            return {"error": "Could not extract content from webpage."}

        return {"content": content}

    except requests.exceptions.RequestException as e:
        return {"error": str(e)}