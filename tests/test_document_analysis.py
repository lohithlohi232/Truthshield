"""Tests for the Document Analysis module (PDF, DOCX, DOC)."""

from __future__ import annotations

import io

import pymupdf as fitz
import pytest
from docx import Document as DocxDocument
from fastapi.testclient import TestClient

from app.services import document_service
from conftest import register_and_get_headers

pytestmark = pytest.mark.unit


def _make_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "TruthShield AI Confidential Evaluation Report\nDate: 2026-12-01")
    doc.set_metadata({"title": "Evaluation Doc", "author": "Dr. Tester", "creator": "PyMuPDF"})
    return doc.tobytes()


def _make_docx_bytes() -> bytes:
    doc = DocxDocument()
    doc.core_properties.title = "Sample DOCX Contract"
    doc.core_properties.author = "Legal Team"
    doc.add_paragraph("Clause 1: Preliminary verification of contract terms.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_document_upload_validation_and_metadata(client: TestClient) -> None:
    headers = register_and_get_headers(client, email="doc1@example.com")

    # Reject invalid PDF bytes
    bad_pdf = client.post(
        "/api/document-analysis/upload",
        headers=headers,
        files={"file": ("broken.pdf", b"%PDF-1.4\ncorrupted", "application/pdf")},
    )
    assert bad_pdf.status_code == 400

    # Reject invalid DOC bytes (missing OLE2 magic)
    bad_doc = client.post(
        "/api/document-analysis/upload",
        headers=headers,
        files={"file": ("fake.doc", b"not-an-ole-file", "application/msword")},
    )
    assert bad_doc.status_code == 400

    # Upload valid PDF
    pdf_resp = client.post(
        "/api/document-analysis/upload",
        headers=headers,
        files={"file": ("report.pdf", _make_pdf_bytes(), "application/pdf")},
    )
    assert pdf_resp.status_code == 201, pdf_resp.text
    pdf_data = pdf_resp.json()
    assert pdf_data["file_format"] == "PDF"
    assert pdf_data["metadata"]["page_count"] == 1
    assert pdf_data["metadata"]["title"] == "Evaluation Doc"
    assert pdf_data["metadata"]["author"] == "Dr. Tester"

    # Stream PDF file back
    file_resp = client.get(f"/api/document-analysis/{pdf_data['id']}/file", headers=headers)
    assert file_resp.status_code == 200
    assert file_resp.content.startswith(b"%PDF-")

    # Upload valid DOCX
    docx_resp = client.post(
        "/api/document-analysis/upload",
        headers=headers,
        files={
            "file": (
                "contract.docx",
                _make_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_resp.status_code == 201, docx_resp.text
    docx_data = docx_resp.json()
    assert docx_data["file_format"] == "DOCX"
    assert docx_data["metadata"]["title"] == "Sample DOCX Contract"
    assert "Clause 1" in docx_data["preview_text"]


def test_document_screening_and_report_generation(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = register_and_get_headers(client, email="doc2@example.com")

    upload = client.post(
        "/api/document-analysis/upload",
        headers=headers,
        files={"file": ("eval.pdf", _make_pdf_bytes(), "application/pdf")},
    )
    assert upload.status_code == 201
    analysis_id = upload.json()["id"]

    async def _ok_doc_gemini(*_args, **_kwargs):
        return (
            {
                "document_overview": "One-page evaluation document.",
                "possible_tampering_indicators": "No obvious structural tampering observed.",
                "text_formatting_inconsistencies": "Consistent typography across single page.",
                "metadata_inconsistencies": "Metadata fields are internally consistent.",
                "ai_screening_findings": ["Single-page clean layout."],
                "suspicious_indicators": ["No obvious suspicious document indicators observed during preliminary screening."],
                "supporting_explanation": "No anomalies found in text or metadata.",
                "final_assessment": "No Obvious Suspicious Indicators Found",
                "limitations": "AI screening cannot conclusively prove document authenticity or tampering.",
            },
            "primary",
        )

    monkeypatch.setattr(document_service, "analyze_document_with_gemini", _ok_doc_gemini)
    analyzed = client.post(f"/api/document-analysis/{analysis_id}/analyze", headers=headers)
    assert analyzed.status_code == 200
    assert (
        analyzed.json()["screening_result"]["final_assessment"]
        == "No Obvious Suspicious Indicators Found"
    )

    rep = client.post(f"/api/document-analysis/{analysis_id}/report", headers=headers)
    assert rep.status_code == 200
    assert rep.json()["report_id"].startswith("RPT-DA-")
