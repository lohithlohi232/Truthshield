"""Profile API endpoints: view/update personal info, avatar, and password."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.core.dependencies import get_current_user, serialize_user
from app.core.security import hash_password, verify_password
from app.database.database import get_database
from app.models.constants import IMAGE_EXTENSIONS, IMAGE_MIME_TYPES
from app.schemas import PasswordChangeRequest, ProfileUpdateRequest
from app.services.storage_service import (
    delete_uploaded_file,
    get_uploaded_file_path,
    save_uploaded_bytes,
)
from app.utils.file_validator import read_and_validate_upload, validate_image_bytes

router = APIRouter(prefix="/api/profile", tags=["Profile"])


@router.get("")
async def get_profile(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Return the authenticated user's profile."""
    return serialize_user(current_user)


@router.put("")
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Update full name and/or email address for the logged-in user."""
    updates: Dict[str, Any] = {}

    if payload.full_name is not None:
        cleaned_name = payload.full_name.strip()
        if len(cleaned_name) < 2:
            raise HTTPException(
                status_code=400, detail="Full name must be at least 2 characters."
            )
        updates["full_name"] = cleaned_name

    if payload.email is not None:
        normalized_email = payload.email.lower().strip()
        if normalized_email != current_user.get("email"):
            conflict = await db["users"].find_one(
                {"email": normalized_email, "_id": {"$ne": current_user["_id"]}}
            )
            if conflict:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Another account is already using this email address.",
                )
            updates["email"] = normalized_email

    if not updates:
        return serialize_user(current_user)

    updates["updated_at"] = datetime.now(timezone.utc)
    await db["users"].update_one({"_id": current_user["_id"]}, {"$set": updates})
    updated_doc = await db["users"].find_one({"_id": current_user["_id"]})
    return serialize_user(updated_doc)


@router.put("/password")
async def change_password(
    payload: PasswordChangeRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, str]:
    """Change the logged-in user's password using bcrypt."""
    if not verify_password(
        payload.current_password, current_user.get("password_hash", "")
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must differ from your current password.",
        )

    new_hash = hash_password(payload.new_password)
    await db["users"].update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "password_hash": new_hash,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    return {"message": "Password updated successfully."}


@router.post("/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Upload and update the logged-in user's profile picture."""
    data, _, ext = await read_and_validate_upload(
        file, IMAGE_EXTENSIONS, IMAGE_MIME_TYPES, max_size=5 * 1024 * 1024
    )
    validate_image_bytes(data, ext)

    stored_filename, _ = save_uploaded_bytes(data, ext, "avatars")
    old_avatar = current_user.get("avatar_path")

    await db["users"].update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "avatar_path": stored_filename,
                "avatar_filename": stored_filename,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    if old_avatar and old_avatar != stored_filename:
        delete_uploaded_file(old_avatar, "avatars")

    updated_doc = await db["users"].find_one({"_id": current_user["_id"]})
    return serialize_user(updated_doc)


@router.get("/avatar")
async def get_avatar(
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> FileResponse:
    """Stream the logged-in user's profile picture."""
    avatar_name = current_user.get("avatar_path")
    if not avatar_name:
        raise HTTPException(status_code=404, detail="No profile picture uploaded.")
    path = get_uploaded_file_path(avatar_name, "avatars")
    return FileResponse(path=path, headers={"Cache-Control": "no-store"})
