from google.adk.agents import LlmAgent
from .instructions import INSTRUCTION

twitter_rant_agent = LlmAgent(
    name="twitter_rant_agent",
    model="gemini-2.5-flash",
    instruction=INSTRUCTION,
    description="Generates a very short (Twitter-safe) social media rant.",
    output_key="twitter_rant"
)