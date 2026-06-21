"""Central model factory for all LeafLogic agents.

Replaces the old ``utils.LoadModel`` (taskflowai ``OpenaiModels.gpt_4o_mini``).
Everything in the agent layer pulls its model from here, so the model can be
changed in exactly one place.
"""

import os

from langchain.chat_models import init_chat_model

from src.Verdexagent.logger import logging

# Models for the agent stack. The leaf subagents do cheap, well-scoped work and
# stay on the mini model. The coordinator does planning/orchestration, where the
# mini model is prone to tool-call loops, so it gets a stronger model. Both can
# be overridden from the environment without touching code.
DEFAULT_MODEL = os.getenv("AGENT_MODEL", "openai:gpt-4o-mini")
COORDINATOR_MODEL = os.getenv("COORDINATOR_MODEL", "openai:gpt-4o")


def get_model(model_name: str = DEFAULT_MODEL, temperature: float = 0.0):
    """Build and return a LangChain chat model.

    Validates the OpenAI key only when actually called (lazy validation, same
    behaviour as the old ``validate_api_keys``).
    """
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to your environment or .env file."
        )

    logging.info("Initializing chat model: %s", model_name)
    return init_chat_model(model_name, temperature=temperature)