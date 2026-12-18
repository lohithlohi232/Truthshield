"""Settings API endpoints: real system status checks and encrypted Gemini API key management."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.security import encrypt_secret, mask_api_key
from app.database.database import check_mongo_health, get_database
from app.schemas import ApiKeyTestRequest, ApiKeyUpdateRequest
from app.services.gemini_service import (
    check_gemini_connection_status,
    resolve_user_keys,
    test_gemini_api_key,
)

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("/status")
async def get_settings_status(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Return real backend, API, MongoDB, and Gemini connection status plus masked key info."""
    user_id = str(current_user["_id"])
    now_iso = datetime.now(timezone.utc).isoformat()

    mongo_ok, mongo_msg = await check_mongo_health()
    gemini_status = await check_gemini_connection_status(db, user_id)

    primary_key, custom_key = await resolve_user_keys(db, user_id)
    settings_doc = await db["user_settings"].find_one({"user_id": user_id})

    return {
        "checked_at": now_iso,
        "connections": {
            "backend_server": {
                "status": "Connected",
                "connected": True,
                "message": "FastAPI backend server is online.",
            },
            "api_connection": {
                "status": "Connected",
                "connected": True,
                "message": "Authenticated API channel is operational.",
            },
            "mongodb": {
                "status": "Connected" if mongo_ok else "Disconnected",
                "connected": mongo_ok,
                "message": mongo_msg,
            },
            "gemini_api": {
                "status": gemini_status["status_label"],
                "connected": gemini_status["connected"],
                "message": gemini_status["message"],
                "active_source": gemini_status["active_source"],
            },
        },
        "gemini_config": {
            "model": settings.GEMINI_MODEL,
            "primary_configured": bool(primary_key),
            "primary_masked": mask_api_key(primary_key) if primary_key else "Not Configured",
            "primary_status": gemini_status["primary"],
            "custom_configured": bool(custom_key),
            "custom_masked": mask_api_key(custom_key) if custom_key else "Not Configured",
            "custom_status": gemini_status["custom"],
            "custom_updated_at": (
                settings_doc.get("updated_at") if settings_doc else None
            ),
            "quota_note": "Connection checks verify API reachability and key authentication only; remaining Gemini quota is not exposed by the provider.",
        },
    }


@router.post("/gemini-key/test")
async def test_gemini_key(
    payload: ApiKeyTestRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Validate a candidate Gemini API key (or existing configured keys) without saving."""
    user_id = str(current_user["_id"])
    candidate = (payload.api_key or "").strip()

    if candidate:
        ok, message = test_gemini_api_key(candidate)
        return {
            "valid": ok,
            "status": "Connected" if ok else "Disconnected",
            "message": message,
            "tested_source": "provided_key",
        }

    # Test active configured keys if no candidate provided
    gemini_status = await check_gemini_connection_status(db, user_id)
    return {
        "valid": gemini_status["connected"],
        "status": gemini_status["status_label"],
        "message": gemini_status["message"],
        "tested_source": gemini_status["active_source"],
    }


@router.put("/gemini-key")
async def update_gemini_key(
    payload: ApiKeyUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Validate and securely store an encrypted custom/backup Gemini API key."""
    user_id = str(current_user["_id"])
    candidate = payload.api_key.strip()

    ok, message = test_gemini_api_key(candidate)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"API key validation failed; previous working key (if any) was retained. Reason: {message}",
        )

    encrypted = encrypt_secret(candidate)
    now = datetime.now(timezone.utc)
    await db["user_settings"].update_one(
        {"user_id": user_id},
        {
            "$set": {
                "user_id": user_id,
                "encrypted_custom_gemini_key": encrypted,
                "masked_custom_gemini_key": mask_api_key(candidate),
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )

    return {
        "message": "Custom Gemini API key validated, encrypted, and saved. It is active immediately without restart.",
        "masked_key": mask_api_key(candidate),
        "connection_status": "Connected",
        "details": message,
        "updated_at": now,
    }


@router.delete("/gemini-key")
async def delete_custom_gemini_key(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, str]:
    """Remove the user's stored custom/backup Gemini API key."""
    user_id = str(current_user["_id"])
    await db["user_settings"].delete_one({"user_id": user_id})
    return {"message": "Custom Gemini API key removed."}
