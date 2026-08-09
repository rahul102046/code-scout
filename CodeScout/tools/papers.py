import requests

HF_PAPERS_URL = "https://huggingface.co/api/papers/search"


def paper_search(query: str, limit: int = 5) -> dict:
    """
    Search Hugging Face Papers.

    Returns:
    {
        "papers": [
            {
                "title": "...",
                "arxiv_id": "...",
                "authors": [...],
                "abstract": "..."
            }
        ]
    }

    or

    {
        "error": "..."
    }
    """

    try:
        response = requests.get(
            HF_PAPERS_URL,
            params={
                "q": query,
                "limit": limit,
            },
            timeout=10,
        )

        response.raise_for_status()

        data = response.json()

        papers = []

        for paper in data:
            paper_info = paper.get("paper", {})

            papers.append(
                {
                    "title": paper_info.get("title", ""),
                    "arxiv_id": paper_info.get("id", ""),
                    "authors": [
                        author.get("name", "")
                        for author in paper_info.get("authors", [])
                    ],
                    "abstract": paper_info.get("summary", ""),
                }
            )

        return {"papers": papers}

    except requests.exceptions.RequestException as e:
        return {"error": str(e)}
def read_paper(arxiv_id: str) -> dict:
    """
    Read a paper from Hugging Face Papers as Markdown.

    Returns:
    {
        "content": "..."
    }

    or

    {
        "error": "..."
    }
    """

    try:
        url = f"https://huggingface.co/papers/{arxiv_id}.md"

        response = requests.get(url, timeout=15)

        response.raise_for_status()

        markdown = response.text

        if not markdown.strip():
            return {"error": "Paper content is empty."}

        return {
            "paper_id": arxiv_id,
            "content": markdown,
        }

    except requests.exceptions.RequestException as e:
        return {"error": str(e)}
