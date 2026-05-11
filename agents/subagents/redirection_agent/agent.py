from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool
from .instructions import INSTRUCTION
from .tools import generate_universal_links

redirection_agent = LlmAgent(
    name="redirect_agent",
    model="gemini-2.5-flash",
    instruction=INSTRUCTION,
    description="Provides redirecting url to the user for posting rants",
    tools=[FunctionTool(generate_universal_links)],
)