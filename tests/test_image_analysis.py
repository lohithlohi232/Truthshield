"""Tests for the Image Analysis module: validation, metadata, Gemini screening, and PDF."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.services import image_service
from app.services.gemini_service import GeminiServiceError
from conftest import (
    make_test_jpeg_with_exif_bytes,
    make_test_png_bytes,
    register_and_get_headers,
)

pytestmark = pytest.mark.unit


def test_image_upload_validation_and_metadata(client: TestClient) -> None:
    headers = register_and_get_headers(client, email="img1@example.com")

    # Reject unsupported extension
    bad_ext = client.post(
        "/api/image-analysis/upload",
        headers=headers,
        files={"file": ("malware.exe", b"MZ123", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Reject empty file
    empty_file = client.post(
        "/api/image-analysis/upload",
        headers=headers,
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert empty_file.status_code == 400

    # Reject corrupted bytes masquerading as PNG
    corrupted = client.post(
        "/api/image-analysis/upload",
        headers=headers,
        files={"file": ("fake.png", b"not-a-real-png-at-all", "image/png")},
    )
    assert corrupted.status_code == 400

    # Valid JPEG with EXIF
    jpeg_bytes = make_test_jpeg_with_exif_bytes()
    ok = client.post(
        "/api/image-analysis/upload",
        headers=headers,
        files={"file": ("sample_photo.jpg", jpeg_bytes, "image/jpeg")},
    )
    assert ok.status_code == 201, ok.text
    body = ok.json()
    assert body["file_format"] == "JPEG"
    assert body["metadata"]["dimensions"] == "160 x 120 px"
    assert body["metadata"]["editing_software"] == "TruthShield Test Editor"
    assert body["metadata"]["gps_info"] == "Not Available"


def test_image_analysis_screening_and_failure_handling(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = register_and_get_headers(client, email="img2@example.com")
    other_headers = register_and_get_headers(client, email="img_other@example.com")

    upload = client.post(
        "/api/image-analysis/upload",
        headers=headers,
        files={"file": ("scene.png", make_test_png_bytes(), "image/png")},
    )
    assert upload.status_code == 201
    analysis_id = upload.json()["id"]

    # Cross-user access must fail
    assert client.get(f"/api/image-analysis/{analysis_id}", headers=other_headers).status_code == 404
    assert client.get(f"/api/image-analysis/{analysis_id}/file", headers=other_headers).status_code == 404

    # Gemini failure must return clear error without fabricating results
    async def _fail_gemini(*_args, **_kwargs):
        raise GeminiServiceError("Gemini API key is invalid or unauthorized.", status_code=503)

    monkeypatch.setattr(image_service, "analyze_image_with_gemini", _fail_gemini)
    failed = client.post(f"/api/image-analysis/{analysis_id}/analyze", headers=headers)
    assert failed.status_code == 503
    assert "invalid" in failed.json()["detail"].lower()

    # Successful Gemini screening
    async def _ok_gemini(*_args, **_kwargs):
        return (
            {
                "image_overview": "A solid teal test image.",
                "ai_generated_indicators": "Uniform pixel pattern consistent with synthetic test generation.",
                "manipulation_indicators": "No boundary splicing detected.",
                "visual_inconsistencies": "No lighting anomalies applicable.",
                "ai_screening_findings": ["Uniform color fill observed across frame."],
                "suspicious_indicators": ["Potentially synthetic uniform texture."],
                "supporting_explanation": "Synthetic test image pattern identified during preliminary check.",
                "final_assessment": "Potentially Suspicious",
                "limitations": "Preliminary observation only; not forensic proof.",
            },
            "primary",
        )

    monkeypatch.setattr(image_service, "analyze_image_with_gemini", _ok_gemini)
    analyzed = client.post(f"/api/image-analysis/{analysis_id}/analyze", headers=headers)
    assert analyzed.status_code == 200
    assert analyzed.json()["screening_result"]["final_assessment"] == "Potentially Suspicious"

    # Generate PDF report
    rep = client.post(f"/api/image-analysis/{analysis_id}/report", headers=headers)
    assert rep.status_code == 200
    rep_data = rep.json()
    assert rep_data["report_id"].startswith("RPT-IA-")
    assert rep_data["total_pages"] >= 1
