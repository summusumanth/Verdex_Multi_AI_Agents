"""Web research specialist, built with LangChain's ``create_agent``."""

from langchain.agents import create_agent

from src.Verdexagent.components.agents.llm import get_model
from src.Verdexagent.components.agents.prompts import WEB_RESEARCH_PROMPT
from src.Verdexagent.components.agents.tools.web_search import exa_web_search
from src.Verdexagent.components.agents.tools.wiki import wikipedia_articles


def build_web_research_agent():
    """Return a compiled web-research agent graph."""
    return create_agent(
        model=get_model(),
        tools=[wikipedia_articles, exa_web_search],
        system_prompt=WEB_RESEARCH_PROMPT,
    )
