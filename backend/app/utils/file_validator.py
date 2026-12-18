"""Secure file validation utilities for images, documents, and avatars."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Tuple

import pymupdf as fitz
from docx import Document as DocxDocument
from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.core.config import settings
from app.models.constants import (
    DOCUMENT_EXTENSIONS,
    DOCUMENT_MIME_TYPES,
    IMAGE_EXTENSIONS,
    IMAGE_MIME_TYPES,
)


def _format_size_mb(size_bytes: int) -> str:
    return f"{size_bytes / (1024 * 1024):.1f} MB"


async def read_and_validate_upload(
    file: UploadFile,
    allowed_extensions: set[str],
    allowed_mime_types: set[str],
    max_size: int | None = None,
) -> Tuple[bytes, str, str]:
    """Read upload bytes safely and validate filename, extension, MIME, and size."""
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file was provided.",
        )

    safe_original = Path(file.filename).name.strip()
    if not safe_original:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid filename.",
        )

    ext = Path(safe_original).suffix.lower()
    if ext not in allowed_extensions:
        allowed_str = ", ".join(sorted(e.lstrip(".").upper() for e in allowed_extensions))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext or 'none'}'. Supported formats: {allowed_str}.",
        )

    content_type = (file.content_type or "").lower().strip()
    if content_type and content_type not in allowed_mime_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported MIME type '{content_type}' for {ext} file.",
        )

    limit = max_size or settings.MAX_FILE_SIZE
    data = await file.read(limit + 1)
    if len(data) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes).",
        )
    if len(data) > limit:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {_format_size_mb(limit)}.",
        )

    return data, safe_original, ext


def validate_image_bytes(data: bytes, ext: str) -> Tuple[str, int, int]:
    """Verify magic signature and Pillow readability for JPG/JPEG/PNG/WEBP."""
    if ext in {".jpg", ".jpeg"} and not data.startswith(b"\xff\xd8\xff"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File signature does not match a valid JPEG image.",
        )
    if ext == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File signature does not match a valid PNG image.",
        )
    if ext == ".webp" and not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File signature does not match a valid WEBP image.",
        )

    try:
        with Image.open(io.BytesIO(data)) as img:
            img.verify()
        with Image.open(io.BytesIO(data)) as img:
            img.load()
            fmt = (img.format or ext.lstrip(".")).upper()
            width, height = img.size
            if width <= 0 or height <= 0:
                raise ValueError("Invalid dimensions")
            return fmt, width, height
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image is corrupted or unreadable.",
        ) from exc


def validate_document_bytes(data: bytes, ext: str) -> None:
    """Verify file signature and readability for PDF, DOCX, and DOC."""
    if ext == ".pdf":
        if not data.lstrip().startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File signature does not match a valid PDF document.",
            )
        try:
            with fitz.open(stream=data, filetype="pdf") as doc:
                if doc.page_count == 0:
                    raise ValueError("PDF contains zero pages")
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded PDF is corrupted or unreadable.",
            ) from exc

    elif ext == ".docx":
        if not data.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File signature does not match a valid DOCX archive.",
            )
        try:
            DocxDocument(io.BytesIO(data))
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded DOCX document is corrupted or unreadable.",
            ) from exc

    elif ext == ".doc":
        ole_magic = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
        if not data.startswith(ole_magic):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File signature does not match a valid legacy DOC (OLE2) file.",
            )
        try:
            import olefile

            if not olefile.isOleFile(io.BytesIO(data)):
                raise ValueError("Invalid OLE structure")
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded DOC file is corrupted or unreadable.",
            ) from exc


async def validate_uploaded_image(file: UploadFile) -> Tuple[bytes, str, str, str, int, int]:
    """Validate an uploaded image and return (bytes, original_name, ext, format, width, height)."""
    data, original_name, ext = await read_and_validate_upload(
        file, IMAGE_EXTENSIONS, IMAGE_MIME_TYPES
    )
    fmt, width, height = validate_image_bytes(data, ext)
    return data, original_name, ext, fmt, width, height


async def validate_uploaded_document(file: UploadFile) -> Tuple[bytes, str, str]:
    """Validate an uploaded document and return (bytes, original_name, ext)."""
    data, original_name, ext = await read_and_validate_upload(
        file, DOCUMENT_EXTENSIONS, DOCUMENT_MIME_TYPES
    )
    validate_document_bytes(data, ext)
    return data, original_name, ext
