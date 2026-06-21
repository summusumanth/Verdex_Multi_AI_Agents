"""General web search tool, backed by the Exa API.

Replaces the old ``ExaSearch`` wrapper around ``taskflowai.WebTools``.
"""

import os

from exa_py import Exa
from langchain_core.tools import tool

from src.Verdexagent.logger import logging


def _exa_client() -> Exa:
    api_key = os.getenv("EXA_API_KEY")
    if not api_key:
        raise RuntimeError("EXA_API_KEY is not set in the environment or .env file.")
    return Exa(api_key)


@tool
def exa_web_search(query: str, num_results: int = 5) -> str:
    """Search the web for general information about a crop or plant.

    Use this for current or detailed information that Wikipedia does not cover
    well. Returns titles, URLs, and short text snippets.
    """
    try:
        exa = _exa_client()
        response = exa.search_and_contents(
            query,
            num_results=int(num_results),
            text={"max_characters": 1000},
            type="auto",
        )

        results = getattr(response, "results", []) or []
        if not results:
            return "No web results found."

        blocks = []
        for r in results:
            title = getattr(r, "title", "") or "Untitled"
            url = getattr(r, "url", "") or ""
            text = (getattr(r, "text", "") or "").strip()
            blocks.append(f"### {title}\n{url}\n{text}")
        return "\n\n".join(blocks)

    except Exception as e:
        logging.error("Exa web search failed for '%s': %s", query, e)
        return f"Web search failed: {e}"
