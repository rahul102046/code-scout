"""Search via Serper and extract text from web pages."""

import os

import requests
import trafilatura


def web_search(query: str) -> dict:
    """Return up to five organic results for a query."""
    api_key = os.getenv("SERPER_API_KEY", "").strip()
    if not api_key:
        return {"error": "Set SERPER_API_KEY to enable web search."}

    url = "https://google.serper.dev/search"

    headers = {
        "X-API-KEY": api_key,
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
        return {"error": f"Web search failed: {e}"}

    except ValueError:
        return {"error": "Invalid JSON response from Serper API."}


def web_fetch(url: str) -> dict:
    """Download a page and extract its main text."""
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
