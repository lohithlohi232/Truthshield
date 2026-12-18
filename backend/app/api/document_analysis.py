"""Document Analysis API endpoints (PDF, DOC, DOCX)."""

from __future__ import annotations

from typing import Any, Dict

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.core.dependencies import get_current_user
from app.database.database import get_database
from app.models.constants import MODULE_DOCUMENT_ANALYSIS
from app.services.document_service import (
    run_document_analysis,
    upload_document_for_analysis,
)
from app.services.gemini_service import GeminiServiceError
from app.services.image_service import serialize_analysis
from app.services.report_service import generate_and_store_report
from app.services.storage_service import delete_uploaded_file, get_uploaded_file_path

router = APIRouter(prefix="/api/document-analysis", tags=["Document Analysis"])


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Upload and validate a document (PDF, DOC, DOCX) and extract metadata."""
    return await upload_document_for_analysis(db, str(current_user["_id"]), file)


@router.post("/{analysis_id}/analyze")
async def analyze_document(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Perform preliminary Gemini document screening."""
    try:
        return await run_document_analysis(db, str(current_user["_id"]), analysis_id)
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/{analysis_id}/report")
async def generate_document_report(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Generate and persist a ReportLab PDF report for this Document Analysis."""
    return await generate_and_store_report(
        db, current_user, analysis_id, expected_module=MODULE_DOCUMENT_ANALYSIS
    )


@router.get("/{analysis_id}")
async def get_document_analysis(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Get a Document Analysis record owned by the authenticated user."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(analysis_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_DOCUMENT_ANALYSIS,
        }
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document analysis record not found.")
    return serialize_analysis(doc)


@router.get("/{analysis_id}/file")
async def get_document_file(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> FileResponse:
    """Stream the uploaded document file securely to its owner for preview."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(analysis_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_DOCUMENT_ANALYSIS,
        }
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    file_path = get_uploaded_file_path(doc["stored_filename"], "documents")
    fmt = doc.get("file_format", "").upper()
    media_type = "application/pdf" if fmt == "PDF" else doc.get("mime_type", "application/octet-stream")
    safe_name = "".join(
        ch if ch.isascii() and ch not in {'"', "\r", "\n", "\\"} else "_"
        for ch in doc["original_filename"]
    )
    return FileResponse(
        path=file_path,
        media_type=media_type,
        headers={
            "Content-Disposition": f'inline; filename="{safe_name}"',
            "Cache-Control": "no-store",
        },
    )


@router.delete("/{analysis_id}")
async def delete_document_analysis(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, str]:
    """Remove a document analysis record owned by the user."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(analysis_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_DOCUMENT_ANALYSIS,
        }
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document analysis record not found.")
    delete_uploaded_file(doc.get("stored_filename"), "documents")
    await db["analyses"].delete_one({"_id": doc["_id"]})
    return {"message": "Document analysis removed successfully."}
