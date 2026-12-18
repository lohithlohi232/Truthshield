"""Image Analysis API endpoints."""

from __future__ import annotations

from typing import Any, Dict

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.core.dependencies import get_current_user
from app.database.database import get_database
from app.models.constants import MODULE_IMAGE_ANALYSIS
from app.services.gemini_service import GeminiServiceError
from app.services.image_service import (
    run_image_analysis,
    serialize_analysis,
    upload_image_for_analysis,
)
from app.services.report_service import generate_and_store_report
from app.services.storage_service import delete_uploaded_file, get_uploaded_file_path

router = APIRouter(prefix="/api/image-analysis", tags=["Image Analysis"])


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_image(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Upload and validate an image, extract metadata, and save record."""
    return await upload_image_for_analysis(db, str(current_user["_id"]), file)


@router.post("/{analysis_id}/analyze")
async def analyze_image(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Perform preliminary Gemini visual screening on the uploaded image."""
    try:
        return await run_image_analysis(db, str(current_user["_id"]), analysis_id)
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/{analysis_id}/report")
async def generate_image_report(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Generate and persist a ReportLab PDF report for this Image Analysis."""
    return await generate_and_store_report(
        db, current_user, analysis_id, expected_module=MODULE_IMAGE_ANALYSIS
    )


@router.get("/{analysis_id}")
async def get_image_analysis(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Get an Image Analysis record owned by the authenticated user."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(analysis_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_IMAGE_ANALYSIS,
        }
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Image analysis record not found.")
    return serialize_analysis(doc)


@router.get("/{analysis_id}/file")
async def get_image_file(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> FileResponse:
    """Stream the uploaded image securely to its owner."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(analysis_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_IMAGE_ANALYSIS,
        }
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Image not found.")
    file_path = get_uploaded_file_path(doc["stored_filename"], "images")
    return FileResponse(
        path=file_path,
        media_type=doc.get("mime_type", "image/jpeg"),
        headers={"Cache-Control": "no-store"},
    )


@router.delete("/{analysis_id}")
async def delete_image_analysis(
    analysis_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, str]:
    """Remove an uploaded image analysis record owned by the user."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(analysis_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_IMAGE_ANALYSIS,
        }
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Image analysis record not found.")
    delete_uploaded_file(doc.get("stored_filename"), "images")
    await db["analyses"].delete_one({"_id": doc["_id"]})
    return {"message": "Image analysis removed successfully."}
