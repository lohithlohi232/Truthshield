"""Service layer for the Image Analysis module."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status

from app.models.constants import MODULE_IMAGE_ANALYSIS
from app.services.gemini_service import analyze_image_with_gemini
from app.services.metadata_service import extract_image_metadata
from app.services.storage_service import (
    delete_uploaded_file,
    get_uploaded_file_path,
    save_uploaded_bytes,
)
from app.utils.file_validator import validate_uploaded_image


def serialize_analysis(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Convert an analysis MongoDB document to a safe API response dictionary."""
    return {
        "id": str(doc["_id"]),
        "module_type": doc["module_type"],
        "status": doc.get("status", "ready"),
        "original_filename": doc["original_filename"],
        "file_size": doc["file_size"],
        "file_format": doc["file_format"],
        "metadata": doc.get("metadata", {}),
        "preview_text": doc.get("preview_text"),
        "screening_result": doc.get("screening_result"),
        "investigation_result": doc.get("investigation_result"),
        "report_id": doc.get("report_id"),
        "error_message": doc.get("error_message"),
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


async def upload_image_for_analysis(
    db: Any, user_id: str, file: UploadFile
) -> Dict[str, Any]:
    """Validate, store, extract Pillow metadata, and create an Image Analysis record."""
    data, original_name, ext, fmt, _, _ = await validate_uploaded_image(file)
    stored_filename, stored_path = save_uploaded_bytes(data, ext, "images")
    now = datetime.now(timezone.utc)

    try:
        metadata = extract_image_metadata(stored_path, original_name, len(data))
    except Exception as exc:
        delete_uploaded_file(stored_filename, "images")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to extract metadata from image: {exc}",
        ) from exc

    file_doc = {
        "user_id": user_id,
        "module_type": MODULE_IMAGE_ANALYSIS,
        "category": "images",
        "original_filename": original_name,
        "stored_filename": stored_filename,
        "mime_type": file.content_type or f"image/{fmt.lower()}",
        "file_format": fmt,
        "file_size": len(data),
        "metadata": metadata,
        "created_at": now,
    }
    file_res = await db["uploaded_files"].insert_one(file_doc)

    analysis_doc = {
        "user_id": user_id,
        "module_type": MODULE_IMAGE_ANALYSIS,
        "file_id": str(file_res.inserted_id),
        "category": "images",
        "original_filename": original_name,
        "stored_filename": stored_filename,
        "mime_type": file_doc["mime_type"],
        "file_format": fmt,
        "file_size": len(data),
        "metadata": metadata,
        "status": "ready",
        "screening_result": None,
        "final_assessment": None,
        "report_id": None,
        "error_message": None,
        "created_at": now,
        "updated_at": now,
    }
    res = await db["analyses"].insert_one(analysis_doc)
    analysis_doc["_id"] = res.inserted_id
    return serialize_analysis(analysis_doc)


async def run_image_analysis(db: Any, user_id: str, analysis_id: str) -> Dict[str, Any]:
    """Run Gemini preliminary screening on an uploaded image analysis record."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")

    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(analysis_id),
            "user_id": user_id,
            "module_type": MODULE_IMAGE_ANALYSIS,
        }
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Image analysis record not found.")

    image_path = get_uploaded_file_path(doc["stored_filename"], "images")
    mime_map = {
        "JPEG": "image/jpeg",
        "JPG": "image/jpeg",
        "PNG": "image/png",
        "WEBP": "image/webp",
    }
    mime_type = mime_map.get(doc.get("file_format", "").upper(), "image/jpeg")

    try:
        screening_result, key_source = await analyze_image_with_gemini(
            db, user_id, image_path, mime_type, doc.get("metadata", {})
        )
    except Exception as exc:
        now = datetime.now(timezone.utc)
        err_msg = getattr(exc, "message", str(exc))
        await db["analyses"].update_one(
            {"_id": doc["_id"]},
            {
                "$set": {
                    "status": "failed",
                    "error_message": err_msg,
                    "updated_at": now,
                }
            },
        )
        raise

    now = datetime.now(timezone.utc)
    update_fields = {
        "status": "completed",
        "screening_result": screening_result,
        "final_assessment": screening_result["final_assessment"],
        "key_source_used": key_source,
        "error_message": None,
        "updated_at": now,
    }
    await db["analyses"].update_one({"_id": doc["_id"]}, {"$set": update_fields})
    doc.update(update_fields)
    return serialize_analysis(doc)
