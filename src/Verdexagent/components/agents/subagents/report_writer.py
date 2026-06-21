"""Report-generation specialist, built with LangChain's ``create_agent``.

This is the fourth agent in the system. It does no external lookups; it takes
the structured research the coordinator produced and writes a single clean,
cohesive report in Markdown that the frontend renders and the user downloads.
"""

from langchain.agents import create_agent

from src.Verdexagent.components.agents.llm import get_model
from src.Verdexagent.components.agents.prompts import REPORT_WRITER_PROMPT


def build_report_agent():
    """Return a compiled report-writer agent graph."""
    return create_agent(
        model=get_model(),
        tools=[],  # pure writer — no tool calls needed
        system_prompt=REPORT_WRITER_PROMPT,
    )
