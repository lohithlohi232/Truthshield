"""Service layer for the Image Investigation module (separate from Image Analysis)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status

from app.models.constants import MODULE_IMAGE_INVESTIGATION
from app.services.gemini_service import investigate_image_with_gemini
from app.services.image_service import serialize_analysis
from app.services.metadata_service import extract_image_metadata
from app.services.storage_service import (
    delete_uploaded_file,
    get_uploaded_file_path,
    save_uploaded_bytes,
)
from app.utils.file_validator import validate_uploaded_image


async def upload_image_for_investigation(
    db: Any, user_id: str, file: UploadFile
) -> Dict[str, Any]:
    """Validate, store, extract basic file metadata, and create an Image Investigation record."""
    data, original_name, ext, fmt, _, _ = await validate_uploaded_image(file)
    stored_filename, stored_path = save_uploaded_bytes(data, ext, "images")
    now = datetime.now(timezone.utc)

    try:
        metadata = extract_image_metadata(stored_path, original_name, len(data))
    except Exception as exc:
        delete_uploaded_file(stored_filename, "images")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to read uploaded image: {exc}",
        ) from exc

    file_doc = {
        "user_id": user_id,
        "module_type": MODULE_IMAGE_INVESTIGATION,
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

    investigation_doc = {
        "user_id": user_id,
        "module_type": MODULE_IMAGE_INVESTIGATION,
        "file_id": str(file_res.inserted_id),
        "category": "images",
        "original_filename": original_name,
        "stored_filename": stored_filename,
        "mime_type": file_doc["mime_type"],
        "file_format": fmt,
        "file_size": len(data),
        "metadata": metadata,
        "status": "ready",
        "investigation_result": None,
        "final_assessment": None,
        "report_id": None,
        "error_message": None,
        "created_at": now,
        "updated_at": now,
    }
    res = await db["analyses"].insert_one(investigation_doc)
    investigation_doc["_id"] = res.inserted_id
    return serialize_analysis(investigation_doc)


async def run_image_investigation(
    db: Any, user_id: str, investigation_id: str
) -> Dict[str, Any]:
    """Run Gemini scene-level investigation examination on an uploaded image."""
    if not ObjectId.is_valid(investigation_id):
        raise HTTPException(status_code=400, detail="Invalid investigation ID.")

    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(investigation_id),
            "user_id": user_id,
            "module_type": MODULE_IMAGE_INVESTIGATION,
        }
    )
    if not doc:
        raise HTTPException(
            status_code=404, detail="Image investigation record not found."
        )

    image_path = get_uploaded_file_path(doc["stored_filename"], "images")
    mime_map = {
        "JPEG": "image/jpeg",
        "JPG": "image/jpeg",
        "PNG": "image/png",
        "WEBP": "image/webp",
    }
    mime_type = mime_map.get(doc.get("file_format", "").upper(), "image/jpeg")

    try:
        investigation_result, key_source = await investigate_image_with_gemini(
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
        "investigation_result": investigation_result,
        "final_assessment": "Leads Identified"
        if investigation_result.get("unusual_or_suspicious_elements")
        else "Completed",
        "key_source_used": key_source,
        "error_message": None,
        "updated_at": now,
    }
    await db["analyses"].update_one({"_id": doc["_id"]}, {"$set": update_fields})
    doc.update(update_fields)
    return serialize_analysis(doc)
