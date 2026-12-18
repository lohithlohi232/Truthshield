"""MongoDB database client and connection lifecycle management."""

from __future__ import annotations

import logging
from typing import Any, Optional, Tuple

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from app.core.config import settings

logger = logging.getLogger("truthshield.database")


class DatabaseManager:
    """Holds the Motor client and active database reference."""

    client: Optional[AsyncIOMotorClient] = None
    db: Optional[Any] = None


db_manager = DatabaseManager()


async def connect_to_mongo() -> None:
    """Initialize the MongoDB client and attempt index creation."""
    if db_manager.client is None:
        db_manager.client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=2500,
            connectTimeoutMS=2500,
        )
        db_manager.db = db_manager.client[settings.DATABASE_NAME]

    try:
        await db_manager.db.command("ping")
        await ensure_indexes(db_manager.db)
        logger.info("Connected to MongoDB database '%s'.", settings.DATABASE_NAME)
    except Exception as exc:
        logger.warning(
            "MongoDB is not reachable at startup (%s). "
            "Health checks will report Disconnected until MongoDB is available.",
            exc,
        )


async def ensure_indexes(db: Any) -> None:
    """Ensure required MongoDB indexes exist."""
    await db["users"].create_index([("email", ASCENDING)], unique=True)
    await db["uploaded_files"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db["analyses"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db["analyses"].create_index([("user_id", ASCENDING), ("module_type", ASCENDING)])
    await db["reports"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db["reports"].create_index([("report_id", ASCENDING)], unique=True)
    await db["user_settings"].create_index([("user_id", ASCENDING)], unique=True)


async def close_mongo_connection() -> None:
    """Close the MongoDB client cleanly."""
    if db_manager.client is not None:
        db_manager.client.close()
        db_manager.client = None
        db_manager.db = None


def get_database() -> AsyncIOMotorDatabase:
    """FastAPI dependency returning the active database instance."""
    if db_manager.db is None:
        db_manager.client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=2500,
            connectTimeoutMS=2500,
        )
        db_manager.db = db_manager.client[settings.DATABASE_NAME]
    return db_manager.db


async def check_mongo_health() -> Tuple[bool, str]:
    """Ping MongoDB and return (is_connected, message)."""
    db = get_database()
    try:
        await db.command("ping")
        return True, "Connected"
    except Exception as exc:
        return False, f"MongoDB connection failed: {exc}"
