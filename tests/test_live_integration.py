"""Live end-to-end integration tests against real local MongoDB and live Gemini API.

Run explicitly with:
    pytest tests/test_live_integration.py -m integration -v
"""

from __future__ import annotations

import io
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pymongo
import pymupdf as fitz
import pytest
from docx import Document as DocxDocument
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.main import app  # noqa: E402
from app.models.constants import ASSESSMENT_LABELS  # noqa: E402
from app.services.storage_service import (  # noqa: E402
    delete_uploaded_file,
    get_report_file_path,
    get_uploaded_file_path,
)
from fastapi import HTTPException  # noqa: E402

pytestmark = pytest.mark.integration


def _make_rich_scene_jpeg() -> bytes:
    """Create a multi-element JPEG image with real EXIF metadata for live Gemini screening."""
    img = Image.new("RGB", (512, 384), color=(232, 238, 245))
    draw = ImageDraw.Draw(img)
    # Sky/wall & floor
    draw.rectangle([0, 260, 512, 384], fill=(180, 150, 120))
    # Table
    draw.rectangle([90, 210, 420, 275], fill=(110, 72, 42))
    draw.rectangle([105, 275, 125, 340], fill=(85, 55, 32))
    draw.rectangle([385, 275, 405, 340], fill=(85, 55, 32))
    # Laptop-like rectangle & coffee mug on table
    draw.rectangle([150, 155, 265, 210], fill=(45, 55, 72))
    draw.rectangle([140, 205, 275, 215], fill=(100, 116, 139))
    draw.ellipse([315, 185, 345, 212], fill=(220, 38, 38))
    # Window on right
    draw.rectangle([380, 40, 485, 175], fill=(135, 206, 235), outline=(70, 50, 35), width=4)

    exif = Image.Exif()
    exif[271] = "TruthShieldCam"
    exif[272] = "TS-100"
    exif[305] = "Pillow Test Suite"
    exif[36867] = "2026:12:18 10:15:00"
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif, quality=92)
    return buf.getvalue()


def _make_sample_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Quarterly Security & Audit Memorandum\n\n"
        "Prepared by: Internal Audit Office\n"
        "Date: December 15, 2026\n\n"
        "1. Summary\n"
        "All quarterly expense vouchers were reconciled against bank statements.\n"
        "Total approved disbursement: USD 14,250.00.\n"
        "2. Verification\n"
        "Supporting receipts are archived in the central repository.",
    )
    doc.set_metadata(
        {
            "title": "Quarterly Audit Memo",
            "author": "Internal Audit Office",
            "creator": "TruthShield Integration Test",
        }
    )
    return doc.tobytes()


def _make_sample_docx() -> bytes:
    doc = DocxDocument()
    doc.core_properties.title = "Sample Policy Document"
    doc.core_properties.author = "Policy Officer"
    doc.add_paragraph("Section 1: Standard operating procedures for evidence handling.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_live_end_to_end_workflows_and_security() -> None:
    """Full live integration test: MongoDB + Gemini + ReportLab + Auth + Security."""
    sync_client = pymongo.MongoClient(settings.MONGODB_URL, serverSelectionTimeoutMS=3000)
    try:
        sync_client.admin.command("ping")
    except Exception as exc:
        pytest.fail(f"Local MongoDB is required for live integration tests: {exc}")

    if not settings.GEMINI_API_KEY:
        pytest.fail("GEMINI_API_KEY must be configured in backend/.env for live integration tests.")

    live_db = sync_client[settings.DATABASE_NAME]
    tag = uuid.uuid4().hex[:8]
    user_a_email = f"live_user_a_{tag}@example.com"
    user_b_email = f"live_user_b_{tag}@example.com"
    created_user_ids: list[str] = []
    created_report_files: list[Path] = []
    created_upload_files: list[tuple[str, str]] = []

    try:
        with TestClient(app) as client:
            # 1. Health check (live MongoDB)
            health = client.get("/api/health")
            assert health.status_code == 200
            assert health.json()["backend"] == "Connected"
            assert health.json()["mongodb"] == "Connected"

            # 2. Register & Login User A and User B
            reg_a = client.post(
                "/api/auth/register",
                json={
                    "full_name": "Live Tester A",
                    "email": user_a_email,
                    "password": "LivePassword123!",
                },
            )
            assert reg_a.status_code == 201, reg_a.text
            user_a_id = reg_a.json()["user"]["id"]
            created_user_ids.append(user_a_id)

            login_a = client.post(
                "/api/auth/login",
                json={"email": user_a_email, "password": "LivePassword123!"},
            )
            assert login_a.status_code == 200
            headers_a = {"Authorization": f"Bearer {login_a.json()['access_token']}"}

            reg_b = client.post(
                "/api/auth/register",
                json={
                    "full_name": "Live Tester B",
                    "email": user_b_email,
                    "password": "LivePassword123!",
                },
            )
            assert reg_b.status_code == 201
            user_b_id = reg_b.json()["user"]["id"]
            created_user_ids.append(user_b_id)
            headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

            # Verify bcrypt hash in real MongoDB
            db_user_a = live_db["users"].find_one({"email": user_a_email})
            assert db_user_a is not None
            assert db_user_a["password_hash"].startswith("$2")
            assert db_user_a["password_hash"] != "LivePassword123!"

            # Verify expired JWT is rejected
            expired_token = jwt.encode(
                {
                    "sub": user_a_id,
                    "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
                    "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
                },
                settings.SECRET_KEY,
                algorithm=settings.ALGORITHM,
            )
            assert (
                client.get(
                    "/api/auth/me",
                    headers={"Authorization": f"Bearer {expired_token}"},
                ).status_code
                == 401
            )

            # 3. Settings live connection status, encrypted custom key, and CORS check
            cors_ok = client.options(
                "/api/health",
                headers={
                    "Origin": "http://localhost:5173",
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert cors_ok.headers.get("access-control-allow-origin") == "http://localhost:5173"

            st_resp = client.get("/api/settings/status", headers=headers_a)
            assert st_resp.status_code == 200
            st_data = st_resp.json()
            assert st_data["connections"]["backend_server"]["status"] == "Connected"
            assert st_data["connections"]["mongodb"]["status"] == "Connected"
            assert st_data["connections"]["gemini_api"]["status"] == "Connected"

            save_key = client.put(
                "/api/settings/gemini-key",
                headers=headers_a,
                json={"api_key": settings.GEMINI_API_KEY},
            )
            assert save_key.status_code == 200, save_key.text
            assert settings.GEMINI_API_KEY not in save_key.text
            saved_setting = live_db["user_settings"].find_one({"user_id": user_a_id})
            assert saved_setting is not None
            assert saved_setting["encrypted_custom_gemini_key"] != settings.GEMINI_API_KEY
            assert client.delete("/api/settings/gemini-key", headers=headers_a).status_code == 200

            # Path traversal guard verification
            with pytest.raises(HTTPException) as exc_info:
                get_uploaded_file_path("../secret.jpg", "images")
            assert exc_info.value.status_code == 400
            with pytest.raises(HTTPException) as exc_rep_info:
                get_report_file_path("..\\evil.pdf", "image_analysis")
            assert exc_rep_info.value.status_code == 400

            # 4. Workflow 1: Image Analysis (live Gemini + ReportLab + MongoDB)
            img_up = client.post(
                "/api/image-analysis/upload",
                headers=headers_a,
                files={"file": ("../../scene_test.jpg", _make_rich_scene_jpeg(), "image/jpeg")},
            )
            assert img_up.status_code == 201, img_up.text
            img_id = img_up.json()["id"]
            assert img_up.json()["original_filename"] == "scene_test.jpg"
            assert img_up.json()["metadata"]["editing_software"] == "Pillow Test Suite"
            assert img_up.json()["metadata"]["gps_info"] == "Not Available"

            img_analyze = client.post(
                f"/api/image-analysis/{img_id}/analyze", headers=headers_a
            )
            assert img_analyze.status_code == 200, img_analyze.text
            img_screen = img_analyze.json()["screening_result"]
            assert img_screen["final_assessment"] in ASSESSMENT_LABELS
            assert img_screen["image_overview"]

            img_rep = client.post(
                f"/api/image-analysis/{img_id}/report", headers=headers_a
            )
            assert img_rep.status_code == 200, img_rep.text
            img_rep_id = img_rep.json()["report_id"]
            assert img_rep_id.startswith("RPT-IA-")

            # 5. Workflow 2: Document Analysis (PDF live Gemini + DOCX upload)
            doc_up = client.post(
                "/api/document-analysis/upload",
                headers=headers_a,
                files={"file": ("audit_memo.pdf", _make_sample_pdf(), "application/pdf")},
            )
            assert doc_up.status_code == 201, doc_up.text
            doc_id = doc_up.json()["id"]
            assert doc_up.json()["metadata"]["page_count"] == 1
            assert doc_up.json()["metadata"]["title"] == "Quarterly Audit Memo"

            doc_analyze = client.post(
                f"/api/document-analysis/{doc_id}/analyze", headers=headers_a
            )
            assert doc_analyze.status_code == 200, doc_analyze.text
            doc_screen = doc_analyze.json()["screening_result"]
            assert doc_screen["final_assessment"] in ASSESSMENT_LABELS

            doc_rep = client.post(
                f"/api/document-analysis/{doc_id}/report", headers=headers_a
            )
            assert doc_rep.status_code == 200, doc_rep.text
            doc_rep_id = doc_rep.json()["report_id"]
            assert doc_rep_id.startswith("RPT-DA-")

            # Verify DOCX upload & extraction too
            docx_up = client.post(
                "/api/document-analysis/upload",
                headers=headers_a,
                files={
                    "file": (
                        "policy.docx",
                        _make_sample_docx(),
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                },
            )
            assert docx_up.status_code == 201
            assert "Section 1" in docx_up.json()["preview_text"]
            assert client.delete(f"/api/document-analysis/{docx_up.json()['id']}", headers=headers_a).status_code == 200

            # 6. Workflow 3: Image Investigation (live Gemini + ReportLab)
            inv_up = client.post(
                "/api/image-investigation/upload",
                headers=headers_a,
                files={"file": ("suspect_room.jpg", _make_rich_scene_jpeg(), "image/jpeg")},
            )
            assert inv_up.status_code == 201, inv_up.text
            inv_id = inv_up.json()["id"]

            inv_run = client.post(
                f"/api/image-investigation/{inv_id}/analyze", headers=headers_a
            )
            assert inv_run.status_code == 200, inv_run.text
            inv_res = inv_run.json()["investigation_result"]
            assert inv_res["scene_description"]
            assert len(inv_res["visible_objects"]) >= 1
            assert len(inv_res["possible_investigation_leads"]) >= 1

            inv_rep = client.post(
                f"/api/image-investigation/{inv_id}/report", headers=headers_a
            )
            assert inv_rep.status_code == 200, inv_rep.text
            inv_rep_id = inv_rep.json()["report_id"]
            assert inv_rep_id.startswith("RPT-II-")

            # 7. Dashboard & Reports Verification in MongoDB
            dash = client.get("/api/dashboard/stats", headers=headers_a)
            assert dash.status_code == 200
            dstats = dash.json()["stats"]
            assert dstats["total_analyses"] == 3
            assert dstats["image_analyses"] == 1
            assert dstats["document_analyses"] == 1
            assert dstats["image_investigations"] == 1
            assert dstats["reports_generated"] == 3

            rep_list = client.get("/api/reports", headers=headers_a)
            assert rep_list.status_code == 200
            assert rep_list.json()["total"] == 3

            # Verify preview & download for all 3 generated PDFs
            for rid in (img_rep_id, doc_rep_id, inv_rep_id):
                prev = client.get(f"/api/reports/{rid}/preview", headers=headers_a)
                assert prev.status_code == 200
                assert prev.content.startswith(b"%PDF-")
                dl = client.get(f"/api/reports/{rid}/download", headers=headers_a)
                assert dl.status_code == 200
                assert dl.content.startswith(b"%PDF-")

            # 8. Cross-user authorization isolation
            assert client.get(f"/api/image-analysis/{img_id}", headers=headers_b).status_code == 404
            assert client.get(f"/api/document-analysis/{doc_id}/file", headers=headers_b).status_code == 404
            assert client.get(f"/api/image-investigation/{inv_id}/file", headers=headers_b).status_code == 404
            assert client.get(f"/api/reports/{img_rep_id}/download", headers=headers_b).status_code == 404

            # Track created files on disk and verify real MongoDB persistence across collections
            assert live_db["uploaded_files"].count_documents({"user_id": user_a_id}) >= 3
            assert live_db["analyses"].count_documents({"user_id": user_a_id}) == 3
            assert live_db["reports"].count_documents({"user_id": user_a_id}) == 3
            for doc in live_db["analyses"].find({"user_id": {"$in": created_user_ids}}):
                created_upload_files.append((doc["stored_filename"], doc["category"]))
            for rep in live_db["reports"].find({"user_id": {"$in": created_user_ids}}):
                sub = rep["analysis_type"]
                created_report_files.append(settings.REPORTS_DIR / sub / rep["stored_filename"])

            # 9. Profile update & password change
            prof_upd = client.put(
                "/api/profile",
                headers=headers_a,
                json={"full_name": "Live Tester A Updated"},
            )
            assert prof_upd.status_code == 200
            assert prof_upd.json()["full_name"] == "Live Tester A Updated"

            pw_upd = client.put(
                "/api/profile/password",
                headers=headers_a,
                json={
                    "current_password": "LivePassword123!",
                    "new_password": "NewLivePassword456!",
                },
            )
            assert pw_upd.status_code == 200
            relogin = client.post(
                "/api/auth/login",
                json={"email": user_a_email, "password": "NewLivePassword456!"},
            )
            assert relogin.status_code == 200
    finally:
        # Clean up test records & files from local MongoDB and disk
        if created_user_ids:
            live_db["users"].delete_many({"email": {"$in": [user_a_email, user_b_email]}})
            live_db["uploaded_files"].delete_many({"user_id": {"$in": created_user_ids}})
            live_db["analyses"].delete_many({"user_id": {"$in": created_user_ids}})
            live_db["reports"].delete_many({"user_id": {"$in": created_user_ids}})
            live_db["user_settings"].delete_many({"user_id": {"$in": created_user_ids}})
        for fname, cat in created_upload_files:
            delete_uploaded_file(fname, cat)
        for rpath in created_report_files:
            if rpath.is_file():
                os.remove(rpath)
        sync_client.close()
