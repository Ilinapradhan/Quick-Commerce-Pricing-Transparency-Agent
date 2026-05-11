import time
import base62
from datetime import datetime
from pymongo.errors import DuplicateKeyError
from core.database import links_collection
from core.logging import logger

async def _create_internal_short_link(long_url: str) -> str:
    """Creates a new short link and saves it to MongoDB."""
    try:
        short_code = base62.encode(time.time_ns())
        link_doc = {
            "_id": short_code,
            "long_url": long_url,
            "created_at": datetime.utcnow()
        }
        await links_collection.insert_one(link_doc)
        
        # Replace this with actual domain in production
        YOUR_SERVER_URL = "https://disha-pocket.neophyte.live"
        return f"{YOUR_SERVER_URL}/r/{short_code}"
        
    except DuplicateKeyError:
        return await _create_internal_short_link(long_url)
    except Exception:
        logger.exception("Failed to create internal short link")
        return ""

async def _shorten_link(long_url: str) -> str:
    """Wrapper for internal shortener with fallback."""
    if not long_url:
        return ""
    try:
        short_url = await _create_internal_short_link(long_url)
        return short_url or long_url
    except Exception:
        logger.exception("_shorten_link wrapper failed")
        return long_url
