from google.adk.agents import LlmAgent
from .instructions import INSTRUCTION

classifier_agent = LlmAgent(
    name="classifier_agent",
    model="gemini-2.5-flash",
    instruction=INSTRUCTION,
    description="Classifies an image as a bill, product, or unknown",
    output_key="image_type"
)
