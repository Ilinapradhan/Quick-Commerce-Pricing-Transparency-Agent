import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from core.config import ALLOWED_ORIGINS
from core.logging import logger
from core.database import session_service
from api.routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("ChecKit API starting...")
    app.state.httpx_client = httpx.AsyncClient(
        timeout=httpx.Timeout(connect=10.0, read=30.0, write=30.0, pool=30.0),
        limits=httpx.Limits(max_keepalive_connections=20, max_connections=100)
    )
    yield
    logger.info("ChecKit API shutting down...")
    await app.state.httpx_client.aclose()

app = FastAPI(title="Checkit API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

if __name__ == "__main__":
    import uvicorn
    from core.config import LOG_LEVEL
    uvicorn.run(app, host="0.0.0.0", port=8013, log_level=LOG_LEVEL.lower())
