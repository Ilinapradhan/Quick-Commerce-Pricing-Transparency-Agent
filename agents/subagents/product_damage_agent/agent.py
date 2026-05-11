from google.adk.agents import LlmAgent
from .instructions import INSTRUCTION

product_damage_agent = LlmAgent(
    name="product_damage_agent",
    model="gemini-2.5-flash",
    instruction=INSTRUCTION,
    description="Inspects product/packaging images for physical damage or quality issues",
    output_key="damage_analysis"
)
