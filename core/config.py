import os
from dotenv import load_dotenv

load_dotenv()

# App Config
APP_NAME = "checkit_api"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# WhatsApp / AiSensy
AISENSY_URL = os.getenv("AISENSY_API_URL", "https://backend.aisensy.com/campaign/t1/api/v2")
AISENSY_KEY = os.getenv("AISENSY_API_KEY", "")
AISENSY_CAMPAIGN = os.getenv("AISENSY_CAMPAIGN", "checkit_sharing_link_response")
AISENSY_USERNAME = os.getenv("AISENSY_DEFAULT_USERNAME", "checkitUser")
AISENSY_CC = os.getenv("AISENSY_DEFAULT_COUNTRY_CODE", "+91")
AISENSY_PARAM_MODE = os.getenv("AISENSY_PARAM_MODE", "body1")
AISENSY_HEADER_MAX = int(os.getenv("AISENSY_HEADER_MAX", "60"))

# Gemini config
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Mongo
MONGODB_URL = os.getenv(
    "MONGODB_URL",
    "mongodb+srv://neoadmin:Azure%40Database%402025@disha-inference-database.mongocluster.cosmos.azure.com/Check-it-prod?authMechanism=SCRAM-SHA-256&retrywrites=false&maxIdleTimeMS=120000&appName=mongosh+1.10.1"
)
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "Check-it-prod")
MONGODB_COLLECTION = os.getenv("MONGODB_COLLECTION", "metadata")

# Redis config
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)

# Timeout configurations
EXTRACTION_TIMEOUT = int(os.getenv("EXTRACTION_TIMEOUT", "180"))  # 3 minutes
CONSISTENCY_TIMEOUT = int(os.getenv("CONSISTENCY_TIMEOUT", "120"))  # 2 minutes
RANT_TIMEOUT = int(os.getenv("RANT_TIMEOUT", "90"))  # 1.5 minutes

# Rant Threshold
RANT_THRESHOLD_INR = 2.0

# CORS
ALLOWED_ORIGINS = [
    "https://checkitout.in",
    "https://www.checkitout.in",
    "https://test.checkitout.in",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
