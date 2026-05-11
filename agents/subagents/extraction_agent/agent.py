from google.adk.agents import LlmAgent
from .instructions import INSTRUCTION

extraction_agent = LlmAgent(
    name="extraction_agent",
    model="gemini-2.5-flash",
    instruction=INSTRUCTION,
    description="Extracts the text from the images",
    output_key="extracted_text"
)
