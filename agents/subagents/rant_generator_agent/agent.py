from google.adk.agents import LlmAgent
from .instructions import INSTRUCTION

rant_generator_agent = LlmAgent(
    name="rant_generator_agent",
    model="gemini-2.5-flash",
    instruction=INSTRUCTION,
    description="Generates a social media rant based on the analysis of quick-commerce bills",
    output_key="social_media_rant"
)