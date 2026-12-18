"""Service layer for the Document Analysis module (PDF, DOCX, DOC)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status

from app.models.constants import MODULE_DOCUMENT_ANALYSIS
from app.services.gemini_service import analyze_document_with_gemini
from app.services.image_service import serialize_analysis
from app.services.metadata_service import extract_document_metadata_and_content
from app.services.storage_service import (
    delete_uploaded_file,
    get_uploaded_file_path,
    save_uploaded_bytes,
)
from app.utils.file_validator import validate_uploaded_document


async def upload_document_for_analysis(
    db: Any, user_id: str, file: UploadFile
) -> Dict[str, Any]:
    """Validate, store, extract document metadata/text, and create an analysis record."""
    data, original_name, ext = await validate_uploaded_document(file)
    stored_filename, stored_path = save_uploaded_bytes(data, ext, "documents")
    now = datetime.now(timezone.utc)

    try:
        metadata, extracted_text, _ = extract_document_metadata_and_content(
            stored_path, original_name, len(data), ext
        )
    except Exception as exc:
        delete_uploaded_file(stored_filename, "documents")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to read or parse uploaded document: {exc}",
        ) from exc

    preview_text = (
        extracted_text[:15000]
        if extracted_text
        else "No extractable plain text was found in this document."
    )

    file_doc = {
        "user_id": user_id,
        "module_type": MODULE_DOCUMENT_ANALYSIS,
        "category": "documents",
        "original_filename": original_name,
        "stored_filename": stored_filename,
        "mime_type": file.content_type or "application/octet-stream",
        "file_format": ext.lstrip(".").upper(),
        "file_size": len(data),
        "metadata": metadata,
        "created_at": now,
    }
    file_res = await db["uploaded_files"].insert_one(file_doc)

    analysis_doc = {
        "user_id": user_id,
        "module_type": MODULE_DOCUMENT_ANALYSIS,
        "file_id": str(file_res.inserted_id),
        "category": "documents",
        "original_filename": original_name,
        "stored_filename": stored_filename,
        "file_ext": ext,
        "mime_type": file_doc["mime_type"],
        "file_format": ext.lstrip(".").upper(),
        "file_size": len(data),
        "metadata": metadata,
        "preview_text": preview_text,
        "extracted_text": extracted_text[:25000],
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


async def run_document_analysis(db: Any, user_id: str, analysis_id: str) -> Dict[str, Any]:
    """Run Gemini preliminary screening on an uploaded document record."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")

    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(analysis_id),
            "user_id": user_id,
            "module_type": MODULE_DOCUMENT_ANALYSIS,
        }
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document analysis record not found.")

    doc_path = get_uploaded_file_path(doc["stored_filename"], "documents")
    ext = doc.get("file_ext") or f".{doc.get('file_format', '').lower()}"

    metadata, extracted_text, page_images = extract_document_metadata_and_content(
        doc_path, doc["original_filename"], doc["file_size"], ext
    )

    try:
        screening_result, key_source = await analyze_document_with_gemini(
            db, user_id, metadata, extracted_text, page_images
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
        "metadata": metadata,
        "screening_result": screening_result,
        "final_assessment": screening_result["final_assessment"],
        "key_source_used": key_source,
        "error_message": None,
        "updated_at": now,
    }
    await db["analyses"].update_one({"_id": doc["_id"]}, {"$set": update_fields})
    doc.update(update_fields)
    return serialize_analysis(doc)
