"""Authentication API endpoints: register, login, logout, and current user."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_current_user, serialize_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.database import get_database
from app.schemas import AuthResponse, UserLoginRequest, UserRegisterRequest

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegisterRequest,
    db: Any = Depends(get_database),
) -> dict:
    """Register a new user account with bcrypt password hashing."""
    normalized_email = payload.email.lower().strip()
    existing = await db["users"].find_one({"email": normalized_email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    now = datetime.now(timezone.utc)
    user_doc = {
        "full_name": payload.full_name.strip(),
        "email": normalized_email,
        "password_hash": hash_password(payload.password),
        "role": "User",
        "status": "Active",
        "avatar_filename": None,
        "avatar_path": None,
        "created_at": now,
        "updated_at": now,
    }
    result = await db["users"].insert_one(user_doc)
    user_doc["_id"] = result.inserted_id

    token = create_access_token(subject=str(result.inserted_id))
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user_doc),
    }


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: UserLoginRequest,
    db: Any = Depends(get_database),
) -> dict:
    """Authenticate an existing user and issue a JWT access token."""
    normalized_email = payload.email.lower().strip()
    user_doc = await db["users"].find_one({"email": normalized_email})
    if not user_doc or not verify_password(payload.password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email address or password.",
        )

    if user_doc.get("status", "Active") != "Active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This user account is currently inactive.",
        )

    token = create_access_token(subject=str(user_doc["_id"]))
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user_doc),
    }


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)) -> dict:
    """Acknowledge logout for the authenticated user."""
    return {"message": "Logged out successfully.", "user_id": str(current_user["_id"])}


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)) -> dict:
    """Return the authenticated user's profile."""
    return serialize_user(current_user)
