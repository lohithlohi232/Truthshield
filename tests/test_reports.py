"""Tests for the central Reports module: listing, search, filters, PDF preview/download, ownership."""

from __future__ import annotations

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from app.services import image_service, investigation_service
from conftest import make_test_png_bytes, register_and_get_headers

pytestmark = pytest.mark.unit


def test_reports_listing_filtering_pdf_download_and_isolation(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner_headers = register_and_get_headers(client, email="rep_owner@example.com")
    other_headers = register_and_get_headers(client, email="rep_other@example.com")

    async def _ok_img(*_args, **_kwargs):
        return (
            {
                "image_overview": "Overview",
                "ai_generated_indicators": "None",
                "manipulation_indicators": "None",
                "visual_inconsistencies": "None",
                "ai_screening_findings": ["Finding A"],
                "suspicious_indicators": ["No obvious suspicious indicators"],
                "supporting_explanation": "Explanation",
                "final_assessment": "No Obvious Suspicious Indicators Found",
                "limitations": "Preliminary only.",
            },
            "primary",
        )

    async def _ok_inv(*_args, **_kwargs):
        return (
            {
                "scene_description": "Scene",
                "environment_and_surroundings": "Indoor",
                "visible_objects": ["Desk"],
                "people_visible_characteristics": "No people visible.",
                "relevant_visual_evidence": ["Item 1"],
                "relationships_between_elements": "Near wall",
                "unusual_or_suspicious_elements": ["None"],
                "possible_investigation_leads": ["Check logs"],
                "further_examination_recommendations": ["Verify source"],
                "overall_assessment_summary": "Completed",
                "investigation_limitations": "Preliminary only.",
            },
            "primary",
        )

    monkeypatch.setattr(image_service, "analyze_image_with_gemini", _ok_img)
    monkeypatch.setattr(investigation_service, "investigate_image_with_gemini", _ok_inv)

    # Create 1 Image Analysis report and 1 Image Investigation report
    u1 = client.post(
        "/api/image-analysis/upload",
        headers=owner_headers,
        files={"file": ("cafe_bicycle.png", make_test_png_bytes(), "image/png")},
    ).json()["id"]
    client.post(f"/api/image-analysis/{u1}/analyze", headers=owner_headers)
    r1 = client.post(f"/api/image-analysis/{u1}/report", headers=owner_headers).json()

    u2 = client.post(
        "/api/image-investigation/upload",
        headers=owner_headers,
        files={"file": ("alley_scene.png", make_test_png_bytes(), "image/png")},
    ).json()["id"]
    client.post(f"/api/image-investigation/{u2}/analyze", headers=owner_headers)
    r2 = client.post(f"/api/image-investigation/{u2}/report", headers=owner_headers).json()

    # Stats check
    stats = client.get("/api/reports/stats", headers=owner_headers).json()
    assert stats["total_reports"] == 2
    assert stats["image_analysis_reports"] == 1
    assert stats["image_investigation_reports"] == 1

    # Search filter
    filtered = client.get(
        "/api/reports",
        headers=owner_headers,
        params={"search": "cafe_bicycle"},
    ).json()
    assert filtered["total"] == 1
    assert filtered["reports"][0]["report_id"] == r1["report_id"]

    # Type filter
    inv_only = client.get(
        "/api/reports",
        headers=owner_headers,
        params={"analysis_type": "image_investigation"},
    ).json()
    assert inv_only["total"] == 1
    assert inv_only["reports"][0]["report_id"] == r2["report_id"]

    # Preview & download return real PDF bytes readable by PyMuPDF
    preview_resp = client.get(
        f"/api/reports/{r1['report_id']}/preview", headers=owner_headers
    )
    assert preview_resp.status_code == 200
    assert preview_resp.headers["content-type"] == "application/pdf"
    assert preview_resp.content.startswith(b"%PDF-")
    with fitz.open(stream=preview_resp.content, filetype="pdf") as pdf_doc:
        assert pdf_doc.page_count >= 1
        assert "TruthShield AI" in pdf_doc[0].get_text()

    dl_resp = client.get(
        f"/api/reports/{r1['report_id']}/download", headers=owner_headers
    )
    assert dl_resp.status_code == 200
    assert "attachment" in dl_resp.headers.get("content-disposition", "")

    # Another user cannot view, preview, or download owner's report
    assert client.get(f"/api/reports/{r1['report_id']}", headers=other_headers).status_code == 404
    assert client.get(f"/api/reports/{r1['report_id']}/preview", headers=other_headers).status_code == 404
    assert client.get(f"/api/reports/{r1['report_id']}/download", headers=other_headers).status_code == 404
