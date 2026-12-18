"""Tests for the separate Image Investigation module."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.services import investigation_service
from conftest import make_test_png_bytes, register_and_get_headers

pytestmark = pytest.mark.unit


def test_image_investigation_workflow_and_report(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = register_and_get_headers(client, email="inv1@example.com")

    upload = client.post(
        "/api/image-investigation/upload",
        headers=headers,
        files={"file": ("office_scene.png", make_test_png_bytes(200, 150), "image/png")},
    )
    assert upload.status_code == 201
    inv_id = upload.json()["id"]
    assert upload.json()["module_type"] == "image_investigation"

    async def _ok_inv_gemini(*_args, **_kwargs):
        return (
            {
                "scene_description": "Indoor study area with a desk and open window.",
                "environment_and_surroundings": "Daylight entering from right side window.",
                "visible_objects": ["Wooden desk", "Laptop", "Broken ceramic pot"],
                "people_visible_characteristics": "No people are visible in the image.",
                "relevant_visual_evidence": ["Scattered soil near window", "Displaced papers"],
                "relationships_between_elements": "Pot debris lies directly beneath the open window.",
                "unusual_or_suspicious_elements": ["Broken flower pot and spilled soil"],
                "possible_investigation_leads": ["Inspect window latch for signs of disturbance."],
                "further_examination_recommendations": ["Verify original camera EXIF and timestamps."],
                "overall_assessment_summary": "Scene contains visible leads warranting follow-up.",
                "investigation_limitations": "Preliminary AI observations only; not verified facts or forensic proof.",
            },
            "primary",
        )

    monkeypatch.setattr(investigation_service, "investigate_image_with_gemini", _ok_inv_gemini)
    res = client.post(f"/api/image-investigation/{inv_id}/analyze", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["investigation_result"]["people_visible_characteristics"].startswith("No people")
    assert len(body["investigation_result"]["possible_investigation_leads"]) == 1

    rep = client.post(f"/api/image-investigation/{inv_id}/report", headers=headers)
    assert rep.status_code == 200
    assert rep.json()["report_id"].startswith("RPT-II-")

    # Dashboard stats reflect the investigation and generated report
    dash = client.get("/api/dashboard/stats", headers=headers)
    assert dash.status_code == 200
    stats = dash.json()["stats"]
    assert stats["image_investigations"] == 1
    assert stats["reports_generated"] == 1
    assert stats["flagged_results"] == 1
