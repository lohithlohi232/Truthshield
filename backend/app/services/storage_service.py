"""Local file storage with safe UUID filenames and path traversal protection."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, status

from app.core.config import settings
from app.models.constants import (
    MODULE_DOCUMENT_ANALYSIS,
    MODULE_IMAGE_ANALYSIS,
    MODULE_IMAGE_INVESTIGATION,
)


def _safe_resolve(base_dir: Path, filename: str) -> Path:
    """Resolve filename strictly inside base_dir, rejecting traversal attempts."""
    clean_name = Path(filename).name
    if clean_name != filename or not clean_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid storage filename.",
        )
    base_resolved = base_dir.resolve()
    target = (base_resolved / clean_name).resolve()
    if not target.is_relative_to(base_resolved):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied.",
        )
    return target


def save_uploaded_bytes(data: bytes, ext: str, category: str) -> tuple[str, Path]:
    """Save uploaded bytes to backend/uploads/<category>/ using a UUID filename."""
    dir_map = {
        "images": settings.UPLOAD_IMAGES_DIR,
        "documents": settings.UPLOAD_DOCUMENTS_DIR,
        "avatars": settings.UPLOAD_AVATARS_DIR,
    }
    base_dir = dir_map.get(category)
    if base_dir is None:
        raise ValueError(f"Unknown upload category: {category}")

    base_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext.lower()}"
    target_path = _safe_resolve(base_dir, stored_filename)
    target_path.write_bytes(data)
    return stored_filename, target_path


def get_uploaded_file_path(stored_filename: str, category: str) -> Path:
    """Safely resolve a stored upload file path and ensure it exists."""
    dir_map = {
        "images": settings.UPLOAD_IMAGES_DIR,
        "documents": settings.UPLOAD_DOCUMENTS_DIR,
        "avatars": settings.UPLOAD_AVATARS_DIR,
    }
    base_dir = dir_map.get(category)
    if base_dir is None:
        raise HTTPException(status_code=400, detail="Invalid file category.")
    target = _safe_resolve(base_dir, stored_filename)
    if not target.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored file could not be found.",
        )
    return target


def delete_uploaded_file(stored_filename: str | None, category: str) -> None:
    """Delete a stored file if it exists, ignoring missing files."""
    if not stored_filename:
        return
    dir_map = {
        "images": settings.UPLOAD_IMAGES_DIR,
        "documents": settings.UPLOAD_DOCUMENTS_DIR,
        "avatars": settings.UPLOAD_AVATARS_DIR,
    }
    base_dir = dir_map.get(category)
    if base_dir is None:
        return
    try:
        target = _safe_resolve(base_dir, stored_filename)
        if target.is_file():
            target.unlink()
    except HTTPException:
        pass


def get_report_directory(analysis_type: str) -> Path:
    """Return the local directory for the given report analysis type."""
    mapping = {
        MODULE_IMAGE_ANALYSIS: settings.REPORT_IMAGE_ANALYSIS_DIR,
        MODULE_DOCUMENT_ANALYSIS: settings.REPORT_DOC_ANALYSIS_DIR,
        MODULE_IMAGE_INVESTIGATION: settings.REPORT_IMAGE_INVESTIGATION_DIR,
    }
    directory = mapping.get(analysis_type)
    if directory is None:
        raise ValueError(f"Unknown report analysis type: {analysis_type}")
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def save_report_pdf(pdf_bytes: bytes, report_id: str, analysis_type: str) -> tuple[str, Path]:
    """Save a generated PDF report safely and return (stored_filename, full_path)."""
    base_dir = get_report_directory(analysis_type)
    stored_filename = f"{report_id}_{uuid.uuid4().hex[:8]}.pdf"
    target = _safe_resolve(base_dir, stored_filename)
    target.write_bytes(pdf_bytes)
    return stored_filename, target


def get_report_file_path(stored_filename: str, analysis_type: str) -> Path:
    """Safely resolve a generated PDF report file path."""
    base_dir = get_report_directory(analysis_type)
    target = _safe_resolve(base_dir, stored_filename)
    if not target.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generated PDF report file could not be found.",
        )
    return target
