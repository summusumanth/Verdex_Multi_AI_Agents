"""Shopping / price search tools.

Replaces the old ``ExaShoppingSearch`` and ``SerperShoppingSearch`` wrappers
around ``taskflowai.WebTools``.
"""

import os

import requests
from exa_py import Exa
from langchain_core.tools import tool

from src.Verdexagent.logger import logging

SERPER_SHOPPING_URL = "https://google.serper.dev/shopping"


def _exa_client() -> Exa:
    api_key = os.getenv("EXA_API_KEY")
    if not api_key:
        raise RuntimeError("EXA_API_KEY is not set in the environment or .env file.")
    return Exa(api_key.strip())


@tool
def exa_shopping_search(query: str, num_results: int = 5) -> str:
    """Search for shopping/price results for a crop or plant using Exa.

    Use this as the primary price source (and as a fallback when Serper has no
    API key). Returns titles and URLs of shopping pages.
    """
    try:
        exa = _exa_client()
        response = exa.search(
            query,
            type="keyword",
            num_results=int(num_results),
        )
        results = getattr(response, "results", []) or []
        if not results:
            return "No shopping results found."

        lines = []
        for r in results:
            title = getattr(r, "title", "") or "Untitled"
            url = getattr(r, "url", "") or ""
            lines.append(f"- {title}: {url}")
        return "\n".join(lines)

    except Exception as e:
        logging.error("Exa shopping search failed for '%s': %s", query, e)
        return f"Exa shopping search failed: {e}"


@tool
def serper_shopping_search(query: str, num_results: int = 5) -> str:
    """Search Google Shopping for live prices via the Serper API.

    Returns product titles, prices, sources, and links. If the SERPER_API_KEY
    is missing or rejected, advise using exa_shopping_search instead so the
    agent falls back in a single step rather than retrying Serper.
    """
    # .strip() guards against trailing spaces / inline comments accidentally
    # captured from a malformed .env line.
    api_key = (os.getenv("SERPER_API_KEY") or "").strip()
    if not api_key:
        return "SERPER_API_KEY not set; use exa_shopping_search instead."

    try:
        response = requests.post(
            SERPER_SHOPPING_URL,
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": query, "num": int(num_results)},
            timeout=15,
        )

        # 401/403 mean the key is missing scope, invalid, or out of credits.
        # Don't make the model retry Serper — point it straight at the fallback.
        if response.status_code in (401, 403):
            logging.error(
                "Serper rejected the API key (HTTP %s) for '%s'.",
                response.status_code,
                query,
            )
            return (
                "Serper rejected the API key (forbidden). Use exa_shopping_search "
                "instead."
            )

        response.raise_for_status()
        data = response.json()

        items = data.get("shopping", [])[: int(num_results)]
        if not items:
            return "No shopping results found."

        lines = []
        for item in items:
            title = item.get("title", "Unknown product")
            price = item.get("price", "N/A")
            source = item.get("source", "")
            link = item.get("link", "")
            lines.append(f"- {title} — {price} ({source}) {link}".strip())
        return "\n".join(lines)

    except Exception as e:
        logging.error("Serper shopping search failed for '%s': %s", query, e)
        return f"Serper shopping search failed: {e}. Use exa_shopping_search instead."