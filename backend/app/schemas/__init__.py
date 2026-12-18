"""Pydantic schemas for authentication, profile, settings, analyses, and reports."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    role: str
    status: str
    avatar_filename: Optional[str] = None
    has_avatar: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class ApiKeyTestRequest(BaseModel):
    api_key: Optional[str] = Field(None, max_length=256)


class ApiKeyUpdateRequest(BaseModel):
    api_key: str = Field(..., min_length=10, max_length=256)


class AnalysisStatusResponse(BaseModel):
    id: str
    module_type: str
    status: str
    original_filename: str
    file_size: int
    file_format: str
    metadata: Dict[str, Any]
    preview_text: Optional[str] = None
    screening_result: Optional[Dict[str, Any]] = None
    investigation_result: Optional[Dict[str, Any]] = None
    report_id: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ReportSummary(BaseModel):
    id: str
    report_id: str
    report_name: str
    analysis_type: str
    analysis_type_label: str
    analysis_id: str
    source_filename: str
    file_size: int
    total_pages: int
    status: str
    assessment: str
    generated_at: datetime
