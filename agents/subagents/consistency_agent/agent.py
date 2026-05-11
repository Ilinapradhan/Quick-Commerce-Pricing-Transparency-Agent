from google.adk.agents import LlmAgent
from .instructions import INSTRUCTION

consistency_agent = LlmAgent(
    name="consistency_agent",
    model="gemini-2.5-flash",
    instruction=INSTRUCTION,
    description="Analyzes bills for consistency and hidden charges",
    output_key="consistency_analysis"
)