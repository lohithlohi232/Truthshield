"""Centralized Reports API endpoints for Image Analysis, Document Analysis, and Image Investigation."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from app.core.dependencies import get_current_user
from app.database.database import get_database
from app.models.constants import (
    MODULE_DOCUMENT_ANALYSIS,
    MODULE_IMAGE_ANALYSIS,
    MODULE_IMAGE_INVESTIGATION,
)
from app.services.report_service import serialize_report
from app.services.storage_service import get_report_file_path, get_uploaded_file_path

router = APIRouter(prefix="/api/reports", tags=["Reports"])


async def _find_owned_report(db: Any, user_id: str, report_key: str) -> Dict[str, Any]:
    """Locate a report by either report_id code or MongoDB _id, enforcing user ownership."""
    if ObjectId.is_valid(report_key):
        doc = await db["reports"].find_one(
            {
                "user_id": user_id,
                "$or": [{"_id": ObjectId(report_key)}, {"report_id": report_key}],
            }
        )
    else:
        doc = await db["reports"].find_one(
            {"user_id": user_id, "report_id": report_key}
        )
    if not doc:
        raise HTTPException(status_code=404, detail="Report not found.")
    return doc


@router.get("/stats")
async def get_report_stats(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, int]:
    """Return real per-user report counts across all three modules."""
    user_id = str(current_user["_id"])
    image_reports = await db["reports"].count_documents(
        {"user_id": user_id, "analysis_type": MODULE_IMAGE_ANALYSIS}
    )
    doc_reports = await db["reports"].count_documents(
        {"user_id": user_id, "analysis_type": MODULE_DOCUMENT_ANALYSIS}
    )
    inv_reports = await db["reports"].count_documents(
        {"user_id": user_id, "analysis_type": MODULE_IMAGE_INVESTIGATION}
    )
    return {
        "total_reports": image_reports + doc_reports + inv_reports,
        "image_analysis_reports": image_reports,
        "document_analysis_reports": doc_reports,
        "image_investigation_reports": inv_reports,
    }


@router.get("")
async def list_reports(
    search: Optional[str] = Query(None, max_length=120),
    analysis_type: str = Query(
        "all",
        pattern="^(all|image_analysis|document_analysis|image_investigation)$",
    ),
    date_range: str = Query("all", pattern="^(all|today|7d|30d)$"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """List generated reports owned by the user with search and filters."""
    user_id = str(current_user["_id"])
    query: Dict[str, Any] = {"user_id": user_id}

    if analysis_type != "all":
        query["analysis_type"] = analysis_type

    now = datetime.now(timezone.utc)
    if date_range == "today":
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        query["generated_at"] = {"$gte": start_of_day}
    elif date_range == "7d":
        query["generated_at"] = {"$gte": now - timedelta(days=7)}
    elif date_range == "30d":
        query["generated_at"] = {"$gte": now - timedelta(days=30)}

    if search and search.strip():
        escaped = re.escape(search.strip())
        regex = {"$regex": escaped, "$options": "i"}
        query["$or"] = [
            {"report_id": regex},
            {"report_name": regex},
            {"source_filename": regex},
        ]

    cursor = db["reports"].find(query).sort("generated_at", -1)
    docs = await cursor.to_list(length=200)
    return {
        "reports": [serialize_report(d) for d in docs],
        "total": len(docs),
    }


@router.get("/{report_key}")
async def get_report_detail(
    report_key: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Fetch metadata for a single owned report."""
    doc = await _find_owned_report(db, str(current_user["_id"]), report_key)
    return serialize_report(doc)


@router.get("/{report_key}/preview")
async def preview_report_pdf(
    report_key: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> FileResponse:
    """Stream the generated PDF report inline for in-app preview."""
    doc = await _find_owned_report(db, str(current_user["_id"]), report_key)
    pdf_path = get_report_file_path(doc["stored_filename"], doc["analysis_type"])
    safe_dl_name = f"{doc['report_id']}.pdf"
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{safe_dl_name}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/{report_key}/download")
async def download_report_pdf(
    report_key: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> FileResponse:
    """Download the generated PDF report as an attachment."""
    doc = await _find_owned_report(db, str(current_user["_id"]), report_key)
    pdf_path = get_report_file_path(doc["stored_filename"], doc["analysis_type"])
    safe_dl_name = f"{doc['report_id']}.pdf"
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=safe_dl_name,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_dl_name}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/{report_key}/source-preview")
async def get_report_source_preview(
    report_key: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> FileResponse:
    """Stream the source image thumbnail for image-based reports."""
    doc = await _find_owned_report(db, str(current_user["_id"]), report_key)
    if doc.get("source_category") != "images" or not doc.get("source_stored_filename"):
        raise HTTPException(
            status_code=404, detail="No image preview available for this report type."
        )
    file_path = get_uploaded_file_path(doc["source_stored_filename"], "images")
    return FileResponse(
        path=file_path,
        headers={"Cache-Control": "no-store"},
    )
