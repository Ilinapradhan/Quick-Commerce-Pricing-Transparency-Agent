from google.adk.agents import LlmAgent
from .instructions import INSTRUCTION

product_rant_agent = LlmAgent(
    name="product_rant_agent",
    model="gemini-2.5-flash",
    instruction=INSTRUCTION,
    description="Generates a social media rant based on a product damage analysis",
    output_key="product_rant"
)
