import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.commerce import router as commerce_router
from app.core.config import settings
from app.db.session import engine
from app.mcp_server.server import mcp, mcp_app

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("Starting Twiggy Genie API")

    try:
        async with mcp.session_manager.run():
            logger.info("MCP session manager started")
            yield
    finally:
        await engine.dispose()
        logger.info("Database connections closed")


app = FastAPI(
    title=settings.app_name,
    description="AI-powered food ordering platform over MCP.",
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
)
app.include_router(auth_router)
app.include_router(commerce_router)
app.include_router(auth_router)
app.include_router(commerce_router)
app.include_router(chat_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["System"])
async def root():
    return {
        "name": settings.app_name,
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy"}


@app.get("/health/ready", tags=["System"])
async def readiness_check():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "database": "connected",
        }

    except (SQLAlchemyError, OSError, TimeoutError):
        logger.exception("Database readiness check failed")

        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "database": "unavailable",
            },
        )


app.mount("/", mcp_app, name="mcp")
