"""Centralized application configuration loaded from backend/.env."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

logger = logging.getLogger("truthshield.config")

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(dotenv_path=ENV_FILE, override=False)

PLACEHOLDER_VALUES = {
    "",
    "your_primary_gemini_api_key",
    "your_long_random_secret_key",
    "your_separate_encryption_secret_key",
}


def _require_env(name: str, allow_placeholder: bool = False) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required environment variable '{name}'. "
            f"Please configure it in {ENV_FILE}."
        )
    if not allow_placeholder and value in PLACEHOLDER_VALUES:
        raise RuntimeError(
            f"Environment variable '{name}' still contains a placeholder value. "
            f"Please set a secure value in {ENV_FILE}."
        )
    return value


def _parse_int_env(name: str, default: int | None = None) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        if default is not None:
            return default
        raise RuntimeError(f"Missing required integer environment variable '{name}'.")
    try:
        parsed = int(raw)
        if parsed <= 0:
            raise ValueError("must be positive")
        return parsed
    except ValueError as exc:
        raise RuntimeError(
            f"Invalid integer value for environment variable '{name}': '{raw}'."
        ) from exc


class Settings:
    """Validated application configuration."""

    def __init__(self) -> None:
        self.APP_NAME: str = "TruthShield AI"
        self.APP_SUBTITLE: str = "An AI-Based Digital Forensics Screening System"

        self.MONGODB_URL: str = _require_env("MONGODB_URL")
        self.DATABASE_NAME: str = _require_env("DATABASE_NAME")

        self.SECRET_KEY: str = _require_env("SECRET_KEY")
        self.ENCRYPTION_SECRET: str = os.getenv("ENCRYPTION_SECRET", "").strip()
        if not self.ENCRYPTION_SECRET or self.ENCRYPTION_SECRET in PLACEHOLDER_VALUES:
            raise RuntimeError(
                f"Missing or placeholder 'ENCRYPTION_SECRET' in {ENV_FILE}. "
                "A separate encryption secret is required to encrypt stored API keys."
            )

        self.ALGORITHM: str = os.getenv("ALGORITHM", "HS256").strip() or "HS256"
        self.ACCESS_TOKEN_EXPIRE_MINUTES: int = _parse_int_env("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
        self.MAX_FILE_SIZE: int = _parse_int_env("MAX_FILE_SIZE", 10485760)

        raw_gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.GEMINI_API_KEY: str = (
            "" if raw_gemini_key in PLACEHOLDER_VALUES else raw_gemini_key
        )
        if not self.GEMINI_API_KEY:
            logger.warning(
                "GEMINI_API_KEY is not configured or uses a placeholder in backend/.env. "
                "AI screening will require a valid key in .env or Settings."
            )

        self.GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"

        cors_raw = os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).strip()
        self.CORS_ORIGINS: List[str] = [
            origin.strip() for origin in cors_raw.split(",") if origin.strip()
        ]

        # Storage paths outside public frontend folders
        self.BACKEND_DIR: Path = BACKEND_DIR
        self.UPLOADS_DIR: Path = BACKEND_DIR / "uploads"
        self.UPLOAD_IMAGES_DIR: Path = self.UPLOADS_DIR / "images"
        self.UPLOAD_DOCUMENTS_DIR: Path = self.UPLOADS_DIR / "documents"
        self.UPLOAD_AVATARS_DIR: Path = self.UPLOADS_DIR / "avatars"

        self.REPORTS_DIR: Path = BACKEND_DIR / "generated_reports"
        self.REPORT_IMAGE_ANALYSIS_DIR: Path = self.REPORTS_DIR / "image_analysis"
        self.REPORT_DOC_ANALYSIS_DIR: Path = self.REPORTS_DIR / "document_analysis"
        self.REPORT_IMAGE_INVESTIGATION_DIR: Path = (
            self.REPORTS_DIR / "image_investigation"
        )

        self.ensure_directories()

    def ensure_directories(self) -> None:
        """Create required local storage directories if missing."""
        for directory in (
            self.UPLOAD_IMAGES_DIR,
            self.UPLOAD_DOCUMENTS_DIR,
            self.UPLOAD_AVATARS_DIR,
            self.REPORT_IMAGE_ANALYSIS_DIR,
            self.REPORT_DOC_ANALYSIS_DIR,
            self.REPORT_IMAGE_INVESTIGATION_DIR,
        ):
            directory.mkdir(parents=True, exist_ok=True)


settings = Settings()
