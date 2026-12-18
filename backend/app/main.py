"""TruthShield AI FastAPI Application Entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    auth,
    dashboard,
    document_analysis,
    image_analysis,
    image_investigation,
    profile,
    reports,
    settings as settings_router,
)
from app.core.config import settings
from app.database.database import (
    check_mongo_health,
    close_mongo_connection,
    connect_to_mongo,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("truthshield.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Manage MongoDB startup and shutdown lifecycle."""
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_SUBTITLE,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Ensure unexpected errors never leak internal paths or secret details."""
    logger.exception("Unhandled backend error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred while processing your request."},
    )


@app.get("/api/health", tags=["Health"])
async def health_check() -> Dict[str, Any]:
    """Check backend server and MongoDB availability."""
    mongo_ok, mongo_msg = await check_mongo_health()
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "backend": "Connected",
        "mongodb": "Connected" if mongo_ok else "Disconnected",
        "mongodb_detail": mongo_msg,
    }


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(image_analysis.router)
app.include_router(document_analysis.router)
app.include_router(image_investigation.router)
app.include_router(reports.router)
app.include_router(settings_router.router)
app.include_router(profile.router)
