"""Image Investigation API endpoints (separate from Image Analysis)."""

from __future__ import annotations

from typing import Any, Dict

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.core.dependencies import get_current_user
from app.database.database import get_database
from app.models.constants import MODULE_IMAGE_INVESTIGATION
from app.services.gemini_service import GeminiServiceError
from app.services.image_service import serialize_analysis
from app.services.investigation_service import (
    run_image_investigation,
    upload_image_for_investigation,
)
from app.services.report_service import generate_and_store_report
from app.services.storage_service import delete_uploaded_file, get_uploaded_file_path

router = APIRouter(prefix="/api/image-investigation", tags=["Image Investigation"])


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_investigation_image(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Upload and validate a suspicious image for scene-level investigation."""
    return await upload_image_for_investigation(db, str(current_user["_id"]), file)


@router.post("/{investigation_id}/analyze")
async def execute_investigation(
    investigation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Run Gemini scene-level investigation examination."""
    try:
        return await run_image_investigation(
            db, str(current_user["_id"]), investigation_id
        )
    except GeminiServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/{investigation_id}/report")
async def generate_investigation_report(
    investigation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Generate and persist a ReportLab PDF report for this Image Investigation."""
    return await generate_and_store_report(
        db,
        current_user,
        investigation_id,
        expected_module=MODULE_IMAGE_INVESTIGATION,
    )


@router.get("/{investigation_id}")
async def get_investigation(
    investigation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Get an Image Investigation record owned by the authenticated user."""
    if not ObjectId.is_valid(investigation_id):
        raise HTTPException(status_code=400, detail="Invalid investigation ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(investigation_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_IMAGE_INVESTIGATION,
        }
    )
    if not doc:
        raise HTTPException(
            status_code=404, detail="Image investigation record not found."
        )
    return serialize_analysis(doc)


@router.get("/{investigation_id}/file")
async def get_investigation_file(
    investigation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> FileResponse:
    """Stream the uploaded suspicious image securely to its owner."""
    if not ObjectId.is_valid(investigation_id):
        raise HTTPException(status_code=400, detail="Invalid investigation ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(investigation_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_IMAGE_INVESTIGATION,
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


@router.delete("/{investigation_id}")
async def delete_investigation(
    investigation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, str]:
    """Remove an image investigation record owned by the user."""
    if not ObjectId.is_valid(investigation_id):
        raise HTTPException(status_code=400, detail="Invalid investigation ID.")
    doc = await db["analyses"].find_one(
        {
            "_id": ObjectId(investigation_id),
            "user_id": str(current_user["_id"]),
            "module_type": MODULE_IMAGE_INVESTIGATION,
        }
    )
    if not doc:
        raise HTTPException(
            status_code=404, detail="Image investigation record not found."
        )
    delete_uploaded_file(doc.get("stored_filename"), "images")
    await db["analyses"].delete_one({"_id": doc["_id"]})
    return {"message": "Image investigation removed successfully."}
