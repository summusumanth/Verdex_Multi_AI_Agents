"""Price research specialist, built with LangChain's ``create_agent``.

Successor to the old taskflowai ``PriceFetchingAgent``.
"""

from langchain.agents import create_agent

from src.Verdexagent.components.agents.llm import get_model
from src.Verdexagent.components.agents.prompts import PRICE_RESEARCH_PROMPT
from src.Verdexagent.components.agents.tools.shopping import (
    exa_shopping_search,
    serper_shopping_search,
)


def build_price_research_agent():
    """Return a compiled price-research agent graph."""
    return create_agent(
        model=get_model(),
        tools=[serper_shopping_search, exa_shopping_search],
        system_prompt=PRICE_RESEARCH_PROMPT,
    )
