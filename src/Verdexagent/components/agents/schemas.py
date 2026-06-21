"""Structured output schema for plant research.

The deep-agent coordinator plans the research itself, but its final answer is
coerced into this schema. The field names match exactly what
``templates/index.html`` expects (general / health / season / disease / price),
so the frontend stays in sync.

Each field must be a SHORT, self-contained summary for its own tab. Do not
repeat the other sections inside a field, and do not embed images — the tabs
are meant to be skimmable.
"""

from pydantic import BaseModel, Field


class PlantResearch(BaseModel):
    """A complete research profile for a single crop or plant."""

    general: str = Field(
        description=(
            "General information ONLY: scientific classification, origin, "
            "growing regions, common uses, and economic significance. "
            "A few short bullet points or 2-3 short paragraphs. "
            "Do NOT include images, and do NOT repeat health, season, "
            "disease, or price content here."
        )
    )
    health: str = Field(
        description=(
            "Health aspects ONLY: benefits and medicinal uses, nutritional "
            "value, and any risks or toxicity. Keep it short and skimmable. "
            "No images, no other sections."
        )
    )
    season: str = Field(
        description=(
            "Growing season and conditions ONLY: planting and harvesting "
            "seasons, climate, soil and nutrient needs, best practices, and "
            "off-season storage. Keep it short. No images, no other sections."
        )
    )
    disease: str = Field(
        description=(
            "Common diseases and pests for this plant, each with a one-line "
            "symptom description and a practical treatment / management tip. "
            "Format as a short markdown list, e.g. "
            "'- **Early blight** — brown leaf spots; remove affected leaves, "
            "apply copper fungicide.' No images, no other sections."
        )
    )
    price: str = Field(
        description=(
            "Market prices ONLY: current price rates, the cheapest available "
            "price and where it is found, and any notable price trends. "
            "Keep it short. No images, no other sections."
        )
    )
