"""Dashboard statistics and overview chart API endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import get_current_user
from app.database.database import check_mongo_health, get_database
from app.models.constants import (
    MODULE_DOCUMENT_ANALYSIS,
    MODULE_IMAGE_ANALYSIS,
    MODULE_IMAGE_INVESTIGATION,
)
from app.services.gemini_service import check_gemini_connection_status

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


def _period_start(period: str) -> datetime | None:
    now = datetime.now(timezone.utc)
    if period == "7d":
        return now - timedelta(days=7)
    if period == "30d":
        return now - timedelta(days=30)
    if period == "90d":
        return now - timedelta(days=90)
    return None


@router.get("/stats")
async def get_dashboard_stats(
    period: str = Query("all", pattern="^(all|7d|30d|90d)$"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Fetch real per-user dashboard counts, chart data, and live system statuses."""
    user_id = str(current_user["_id"])
    start_dt = _period_start(period)

    base_filter: Dict[str, Any] = {"user_id": user_id}
    if start_dt is not None:
        base_filter["created_at"] = {"$gte": start_dt}

    image_analyses = await db["analyses"].count_documents(
        {**base_filter, "module_type": MODULE_IMAGE_ANALYSIS}
    )
    document_analyses = await db["analyses"].count_documents(
        {**base_filter, "module_type": MODULE_DOCUMENT_ANALYSIS}
    )
    image_investigations = await db["analyses"].count_documents(
        {**base_filter, "module_type": MODULE_IMAGE_INVESTIGATION}
    )
    total_analyses = image_analyses + document_analyses + image_investigations

    report_filter: Dict[str, Any] = {"user_id": user_id}
    if start_dt is not None:
        report_filter["generated_at"] = {"$gte": start_dt}
    reports_generated = await db["reports"].count_documents(report_filter)

    flagged_results = await db["analyses"].count_documents(
        {
            **base_filter,
            "final_assessment": {"$in": ["Potentially Suspicious", "Leads Identified"]},
        }
    )

    mongo_ok, mongo_msg = await check_mongo_health()
    gemini_status = await check_gemini_connection_status(db, user_id)

    return {
        "period": period,
        "stats": {
            "total_analyses": total_analyses,
            "image_analyses": image_analyses,
            "document_analyses": document_analyses,
            "image_investigations": image_investigations,
            "reports_generated": reports_generated,
            "flagged_results": flagged_results,
        },
        "chart_data": [
            {"module": "Image Analysis", "count": image_analyses},
            {"module": "Document Analysis", "count": document_analyses},
            {"module": "Image Investigation", "count": image_investigations},
        ],
        "system_status": {
            "backend": "Connected",
            "mongodb": "Connected" if mongo_ok else "Disconnected",
            "mongodb_message": mongo_msg,
            "gemini": gemini_status["status_label"],
            "gemini_message": gemini_status["message"],
        },
    }
