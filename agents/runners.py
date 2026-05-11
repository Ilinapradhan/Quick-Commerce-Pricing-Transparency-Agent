from google.adk.runners import Runner
from core.config import APP_NAME
from core.database import session_service
from core.logging import logger

# Import subagents
from .subagents.extraction_agent.agent import extraction_agent
from .subagents.consistency_agent.agent import consistency_agent
from .subagents.rant_generator_agent.agent import rant_generator_agent
from .subagents.twitter_rant_agent.agent import twitter_rant_agent
from .subagents.classifier_agent.agent import classifier_agent
from .subagents.product_damage_agent.agent import product_damage_agent
from .subagents.product_rant_agent.agent import product_rant_agent

# Initialize runners
extract_run = Runner(app_name=APP_NAME, agent=extraction_agent, session_service=session_service)
consist_run = Runner(app_name=APP_NAME, agent=consistency_agent, session_service=session_service)
rant_run = Runner(app_name=APP_NAME, agent=rant_generator_agent, session_service=session_service)
rant_twitter_run = Runner(app_name=APP_NAME, agent=twitter_rant_agent, session_service=session_service)
classifier_run = Runner(app_name=APP_NAME, agent=classifier_agent, session_service=session_service)
damage_run = Runner(app_name=APP_NAME, agent=product_damage_agent, session_service=session_service)
product_rant_run = Runner(app_name=APP_NAME, agent=product_rant_agent, session_service=session_service)

logger.info("ADK Runners initialized")
