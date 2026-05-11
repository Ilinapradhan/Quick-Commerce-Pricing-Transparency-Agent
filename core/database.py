from motor.motor_asyncio import AsyncIOMotorClient
from google.adk_community.sessions.redis_session_service import RedisSessionService
from .config import (
    MONGODB_URL, MONGODB_DB_NAME, MONGODB_COLLECTION,
    REDIS_HOST, REDIS_PORT, REDIS_DB, REDIS_PASSWORD
)
from .logging import logger

# MongoDB
try:
    mongo_client = AsyncIOMotorClient(MONGODB_URL)
    mongo_db = mongo_client[MONGODB_DB_NAME]
    metadata_collection = mongo_db[MONGODB_COLLECTION]
    links_collection = mongo_db["short_links"]
    logger.info("MongoDB connection initialized")
except Exception:
    logger.exception("Failed to initialize MongoDB connection")
    mongo_client = None
    metadata_collection = None
    links_collection = None

# Redis
session_service = None
try:
    logger.info(f"Initializing RedisSessionService to connect to {REDIS_HOST}:{REDIS_PORT}")
    redis_kwargs = {
        "host": REDIS_HOST,
        "port": REDIS_PORT,
        "db": REDIS_DB,
        "decode_responses": True,
        "socket_timeout": 30,
        "socket_connect_timeout": 10,
        "retry_on_timeout": True
    }
    if REDIS_PASSWORD:
        redis_kwargs["password"] = REDIS_PASSWORD
    
    session_service = RedisSessionService(**redis_kwargs)
    logger.info("ADK RedisSessionService initialized")
except Exception:
    logger.exception("Failed to initialize RedisSessionService")
    raise
