"""Wikipedia tools: article summaries and image links.

Talks to the MediaWiki API directly with ``requests`` instead of the
unmaintained ``wikipedia`` PyPI package. Two things this buys us:

* A descriptive ``User-Agent`` — Wikimedia now rate-limits / blocks requests
  that use a generic default agent, which is what caused the previous
  "Expecting value: line 1 column 1" JSON errors (the API was returning an
  HTML block page, not JSON).
* Hard timeouts on every call, so a slow or blocked response fails in a couple
  of seconds instead of hanging for ~10s and dragging out the whole run.

No API key is required for Wikipedia.
"""

import requests
from langchain_core.tools import tool

from src.Verdexagent.logger import logging

_API_URL = "https://en.wikipedia.org/w/api.php"
_TIMEOUT = 8  # seconds; fail fast and let the agent fall back to Exa.
_IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png")

# Wikimedia's User-Agent policy asks for an identifier + a contact/URL.
# Replace the URL/contact with your own project link if you have one.
_HEADERS = {
    "User-Agent": (
        "LeafLogic/1.0 (https://github.com/your-org/Verdex_Multi_AI_Agents; "
        "crop-research agent) python-requests"
    )
}


def _api_get(params: dict) -> dict:
    """Call the MediaWiki action API and return parsed JSON.

    Always sends ``format=json`` and the descriptive User-Agent, and raises on
    non-200 responses so the caller can convert it into a clean tool message.
    """
    params = {**params, "format": "json"}
    resp = requests.get(_API_URL, params=params, headers=_HEADERS, timeout=_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


@tool
def wikipedia_articles(query: str, max_results: int = 3) -> str:
    """Fetch Wikipedia article summaries for a crop or plant.

    Returns short summaries for the most relevant matching pages.
    """
    try:
        logging.info("Fetching Wikipedia articles for: %s", query)

        search = _api_get(
            {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": int(max_results),
            }
        )
        titles = [hit["title"] for hit in search.get("query", {}).get("search", [])]
        if not titles:
            return f"No Wikipedia articles found for '{query}'."

        summaries = []
        for title in titles:
            try:
                extract = _api_get(
                    {
                        "action": "query",
                        "prop": "extracts",
                        "exsentences": 5,
                        "explaintext": 1,
                        "redirects": 1,
                        "titles": title,
                    }
                )
                pages = extract.get("query", {}).get("pages", {})
                page = next(iter(pages.values()), {})
                text = (page.get("extract") or "").strip()
                if text:
                    summaries.append(f"## {title}\n{text}")
            except Exception:
                # One bad page (disambiguation, redirect loop) shouldn't kill the rest.
                continue

        return "\n\n".join(summaries) or f"No readable articles for '{query}'."

    except Exception as e:
        logging.error("Wikipedia article search failed for '%s': %s", query, e)
        return f"Wikipedia article search failed: {e}"
