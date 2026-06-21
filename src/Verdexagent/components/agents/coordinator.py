"""Deep-agent coordinator for LeafLogic.

Wraps the two ``create_agent`` specialists (web research + price research) as
Deep Agents subagents. The coordinator owns planning, a scratchpad filesystem,
and task delegation, and decides for itself how to research each plant.

Its final answer is coerced into the ``PlantResearch`` schema so the Flask app
and frontend keep their existing (general / health / season / price) shape.
"""

from deepagents import CompiledSubAgent, create_deep_agent

from src.Verdexagent.components.agents.llm import COORDINATOR_MODEL, get_model
from src.Verdexagent.components.agents.prompts import COORDINATOR_PROMPT
from src.Verdexagent.components.agents.schemas import PlantResearch
from src.Verdexagent.components.agents.subagents.price_research import (
    build_price_research_agent,
)
from src.Verdexagent.components.agents.subagents.web_research import (
    build_web_research_agent,
)


def build_coordinator():
    """Build and return the LeafLogic deep-agent coordinator."""
    web_subagent = CompiledSubAgent(
        name="web-research-agent",
        description=(
            "Researches general information about a crop or plant: "
            "classification, origin, uses, growth conditions, health, "
            "nutrition, pests/diseases, and images."
        ),
        runnable=build_web_research_agent(),
    )

    price_subagent = CompiledSubAgent(
        name="price-research-agent",
        description=(
            "Finds and compares current market prices for a crop or plant and "
            "identifies where it is cheapest."
        ),
        runnable=build_price_research_agent(),
    )

    return create_deep_agent(
        model=get_model(COORDINATOR_MODEL),
        subagents=[web_subagent, price_subagent],
        system_prompt=COORDINATOR_PROMPT,
        response_format=PlantResearch,
    )