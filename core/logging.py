import logging
from .config import LOG_LEVEL

def setup_logging():
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        format='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
    )
    logger = logging.getLogger("checkit")
    
    if LOG_LEVEL == "DEBUG":
        logging.getLogger("google_adk").setLevel(logging.DEBUG)
        logging.getLogger("google_genai").setLevel(logging.DEBUG)
        logging.getLogger("httpx").setLevel(logging.INFO)
    
    return logger

logger = setup_logging()
