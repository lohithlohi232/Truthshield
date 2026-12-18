"""ReportLab PDF generation and report record management for all three modules."""

from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

import pymupdf as fitz  # PyMuPDF for exact page count verification
from bson import ObjectId
from fastapi import HTTPException, status
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.constants import (
    MODULE_DOCUMENT_ANALYSIS,
    MODULE_IMAGE_ANALYSIS,
    MODULE_IMAGE_INVESTIGATION,
    MODULE_LABELS,
    REPORT_PREFIXES,
)
from app.services.storage_service import get_uploaded_file_path, save_report_pdf

PRIMARY_NAVY = colors.HexColor("#0F2136")
TEAL_ACCENT = colors.HexColor("#0D9488")
SLATE_TEXT = colors.HexColor("#1E293B")
MUTED_TEXT = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER_COLOR = colors.HexColor("#CBD5E1")
WARN_BG = colors.HexColor("#FEF3C7")
WARN_TEXT = colors.HexColor("#92400E")


class NumberedCanvasDocTemplate(SimpleDocTemplate):
    """SimpleDocTemplate supporting 'Page X of Y' footers via reportlab canvas."""


def _draw_header_footer(canvas_obj: Any, doc: Any, report_id: str, report_title: str) -> None:
    canvas_obj.saveState()
    width, height = A4
    # Top subtle accent bar
    canvas_obj.setFillColor(PRIMARY_NAVY)
    canvas_obj.rect(0, height - 22, width, 22, fill=1, stroke=0)
    canvas_obj.setFillColor(colors.white)
    canvas_obj.setFont("Helvetica-Bold", 8.5)
    canvas_obj.drawString(40, height - 15, f"TruthShield AI  |  {report_title}")
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawRightString(width - 40, height - 15, f"Report ID: {report_id}")

    # Bottom footer
    canvas_obj.setStrokeColor(BORDER_COLOR)
    canvas_obj.line(40, 36, width - 40, 36)
    canvas_obj.setFillColor(MUTED_TEXT)
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawString(
        40,
        24,
        "Preliminary AI-assisted digital forensics screening report. Not a definitive legal or forensic verdict.",
    )
    canvas_obj.drawRightString(width - 40, 24, f"Page {canvas_obj.getPageNumber()}")
    canvas_obj.restoreState()


def _build_styles() -> Dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "TS_Title",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=PRIMARY_NAVY,
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "TS_Subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=TEAL_ACCENT,
            spaceAfter=12,
        ),
        "section": ParagraphStyle(
            "TS_Section",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=PRIMARY_NAVY,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "TS_Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=SLATE_TEXT,
            spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "TS_Bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13.5,
            textColor=SLATE_TEXT,
            leftIndent=14,
            spaceAfter=4,
        ),
        "label": ParagraphStyle(
            "TS_Label",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=PRIMARY_NAVY,
        ),
        "value": ParagraphStyle(
            "TS_Value",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=SLATE_TEXT,
        ),
    }


def _safe_p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text if text is not None else "Not Available")), style)


def _kv_table(rows: List[tuple[str, Any]], styles: Dict[str, ParagraphStyle]) -> Table:
    table_data = [
        [_safe_p(k, styles["label"]), _safe_p(v, styles["value"])]
        for k, v in rows
    ]
    tbl = Table(table_data, colWidths=[2.1 * inch, 4.7 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return tbl


def _prepare_reportlab_image(image_path: Path, max_w: float = 4.6 * inch, max_h: float = 2.8 * inch) -> Optional[RLImage]:
    """Convert any supported image (including WEBP/RGBA) into an embedded ReportLab image."""
    try:
        with PILImage.open(image_path) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            scale = min(max_w / w, max_h / h, 1.0)
            disp_w = w * scale
            disp_h = h * scale
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=88)
            buf.seek(0)
            return RLImage(buf, width=disp_w, height=disp_h)
    except Exception:
        return None


def _render_pdf_bytes(
    analysis_doc: Dict[str, Any],
    user_doc: Dict[str, Any],
    report_id: str,
    generated_at: datetime,
) -> bytes:
    """Build the module-specific ReportLab PDF bytes."""
    module_type = analysis_doc["module_type"]
    report_title = f"{MODULE_LABELS[module_type]} Report"
    styles = _build_styles()
    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=42,
        bottomMargin=48,
        title=f"TruthShield AI - {report_title} ({report_id})",
        author="TruthShield AI",
    )

    story: List[Any] = []
    story.append(_safe_p("TruthShield AI", styles["title"]))
    story.append(
        _safe_p(
            f"AI-Based Digital Forensics Screening System — {report_title}",
            styles["subtitle"],
        )
    )

    meta = analysis_doc.get("metadata", {})
    summary_rows = [
        ("Report ID", report_id),
        ("Report Type", report_title),
        ("Generated Date & Time", generated_at.strftime("%Y-%m-%d %H:%M:%S UTC")),
        (
            "Investigator / User",
            f"{user_doc.get('full_name', 'User')} ({user_doc.get('email', '')})",
        ),
        ("Source Filename", analysis_doc.get("original_filename", "Not Available")),
        ("File Format", analysis_doc.get("file_format", "Not Available")),
        ("File Size", meta.get("file_size_formatted", "Not Available")),
    ]

    if module_type in (MODULE_IMAGE_ANALYSIS, MODULE_IMAGE_INVESTIGATION):
        summary_rows.append(("Dimensions", meta.get("dimensions", "Not Available")))
    else:
        summary_rows.append(("Page Count", meta.get("page_count", "Not Available")))

    story.append(_kv_table(summary_rows, styles))
    story.append(Spacer(1, 10))

    # Embed uploaded image for Image Analysis & Image Investigation
    if module_type in (MODULE_IMAGE_ANALYSIS, MODULE_IMAGE_INVESTIGATION):
        try:
            img_path = get_uploaded_file_path(analysis_doc["stored_filename"], "images")
            rl_img = _prepare_reportlab_image(img_path)
            if rl_img is not None:
                story.append(_safe_p("Source Image Preview", styles["section"]))
                story.append(rl_img)
                story.append(Spacer(1, 8))
        except Exception:
            pass

    if module_type == MODULE_IMAGE_ANALYSIS:
        res = analysis_doc.get("screening_result") or {}
        story.append(_safe_p("Programmatically Extracted Image Metadata", styles["section"]))
        meta_rows = [
            ("Capture Date (EXIF)", meta.get("capture_date", "Not Available")),
            ("Editing Software", meta.get("editing_software", "Not Available")),
            ("Camera Make / Model", meta.get("camera_model", "Not Available")),
            ("GPS Information", meta.get("gps_info", "Not Available")),
            ("Color Mode", meta.get("color_mode", "Not Available")),
        ]
        story.append(_kv_table(meta_rows, styles))

        story.append(_safe_p("1. Image Overview", styles["section"]))
        story.append(_safe_p(res.get("image_overview", "Not Available"), styles["body"]))

        story.append(_safe_p("2. AI Screening Findings", styles["section"]))
        story.append(
            _safe_p(
                f"AI-Generated Visual Indicators: {res.get('ai_generated_indicators', 'Not Available')}",
                styles["body"],
            )
        )
        story.append(
            _safe_p(
                f"Manipulation Indicators: {res.get('manipulation_indicators', 'Not Available')}",
                styles["body"],
            )
        )
        story.append(
            _safe_p(
                f"Visual Inconsistencies: {res.get('visual_inconsistencies', 'Not Available')}",
                styles["body"],
            )
        )
        for item in res.get("ai_screening_findings", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("3. Suspicious Indicators", styles["section"]))
        for item in res.get("suspicious_indicators", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("4. Supporting Explanation", styles["section"]))
        story.append(_safe_p(res.get("supporting_explanation", "Not Available"), styles["body"]))

        story.append(_safe_p("5. Final Assessment", styles["section"]))
        story.append(
            _kv_table(
                [("Preliminary Assessment", res.get("final_assessment", "Inconclusive"))],
                styles,
            )
        )

        story.append(_safe_p("6. Limitations", styles["section"]))
        story.append(_safe_p(res.get("limitations", "Not Available"), styles["body"]))

    elif module_type == MODULE_DOCUMENT_ANALYSIS:
        res = analysis_doc.get("screening_result") or {}
        story.append(_safe_p("1. Document Overview", styles["section"]))
        story.append(_safe_p(res.get("document_overview", "Not Available"), styles["body"]))

        story.append(_safe_p("2. Extracted Document Metadata", styles["section"]))
        doc_meta_rows = [
            ("Document Title", meta.get("title", "Not Available")),
            ("Author", meta.get("author", "Not Available")),
            ("Creation Date", meta.get("creation_date", "Not Available")),
            ("Modification Date", meta.get("modification_date", "Not Available")),
            ("Software / Producer", meta.get("software", "Not Available")),
            ("Page Count", meta.get("page_count", "Not Available")),
        ]
        for k, v in (meta.get("additional_properties") or {}).items():
            doc_meta_rows.append((k, v))
        story.append(_kv_table(doc_meta_rows, styles))

        story.append(_safe_p("3. AI Screening Findings", styles["section"]))
        story.append(
            _safe_p(
                f"Possible Tampering Indicators: {res.get('possible_tampering_indicators', 'Not Available')}",
                styles["body"],
            )
        )
        story.append(
            _safe_p(
                f"Text & Formatting Inconsistencies: {res.get('text_formatting_inconsistencies', 'Not Available')}",
                styles["body"],
            )
        )
        story.append(
            _safe_p(
                f"Metadata Inconsistencies: {res.get('metadata_inconsistencies', 'Not Available')}",
                styles["body"],
            )
        )
        for item in res.get("ai_screening_findings", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("4. Suspicious Indicators", styles["section"]))
        for item in res.get("suspicious_indicators", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("5. Supporting Explanation", styles["section"]))
        story.append(_safe_p(res.get("supporting_explanation", "Not Available"), styles["body"]))

        story.append(_safe_p("6. Final Assessment", styles["section"]))
        story.append(
            _kv_table(
                [("Preliminary Assessment", res.get("final_assessment", "Inconclusive"))],
                styles,
            )
        )

        story.append(_safe_p("7. Limitations", styles["section"]))
        story.append(_safe_p(res.get("limitations", "Not Available"), styles["body"]))

    elif module_type == MODULE_IMAGE_INVESTIGATION:
        res = analysis_doc.get("investigation_result") or {}
        story.append(_safe_p("1. Scene Description", styles["section"]))
        story.append(_safe_p(res.get("scene_description", "Not Available"), styles["body"]))

        story.append(_safe_p("2. Environment and Surroundings", styles["section"]))
        story.append(_safe_p(res.get("environment_and_surroundings", "Not Available"), styles["body"]))

        story.append(_safe_p("3. Visible Objects", styles["section"]))
        for item in res.get("visible_objects", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("4. People and Their Visible Characteristics", styles["section"]))
        story.append(_safe_p(res.get("people_visible_characteristics", "Not Available"), styles["body"]))

        story.append(_safe_p("5. Relevant Visual Evidence", styles["section"]))
        for item in res.get("relevant_visual_evidence", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("6. Relationships Between Visible Elements", styles["section"]))
        story.append(_safe_p(res.get("relationships_between_elements", "Not Available"), styles["body"]))

        story.append(_safe_p("7. Unusual or Suspicious Elements", styles["section"]))
        for item in res.get("unusual_or_suspicious_elements", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("8. Possible Investigation Leads (AI-Assisted Interpretations)", styles["section"]))
        for item in res.get("possible_investigation_leads", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("9. Further Examination Recommendations", styles["section"]))
        for item in res.get("further_examination_recommendations", []):
            story.append(_safe_p(f"• {item}", styles["bullet"]))

        story.append(_safe_p("Preliminary Investigation Summary", styles["section"]))
        story.append(
            _kv_table(
                [("Summary Assessment", res.get("overall_assessment_summary", "Not Available"))],
                styles,
            )
        )

        story.append(_safe_p("10. Investigation Limitations", styles["section"]))
        story.append(_safe_p(res.get("investigation_limitations", "Not Available"), styles["body"]))

    def _on_page(canvas_obj: Any, doc_obj: Any) -> None:
        _draw_header_footer(canvas_obj, doc_obj, report_id, report_title)

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    return buf.getvalue()


def serialize_report(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a report MongoDB document to a safe API dictionary."""
    return {
        "id": str(doc["_id"]),
        "report_id": doc["report_id"],
        "report_name": doc["report_name"],
        "analysis_type": doc["analysis_type"],
        "analysis_type_label": MODULE_LABELS.get(doc["analysis_type"], doc["analysis_type"]),
        "analysis_id": doc["analysis_id"],
        "source_filename": doc["source_filename"],
        "source_category": doc.get("source_category", "images"),
        "source_stored_filename": doc.get("source_stored_filename"),
        "file_size": doc["file_size"],
        "source_file_size": doc.get("source_file_size"),
        "total_pages": doc.get("total_pages", 1),
        "status": doc.get("status", "Completed"),
        "assessment": doc.get("assessment", "Completed"),
        "generated_at": doc["generated_at"],
    }


async def generate_and_store_report(
    db: Any, user_doc: Dict[str, Any], analysis_id: str, expected_module: Optional[str] = None
) -> Dict[str, Any]:
    """Generate a ReportLab PDF for a completed analysis/investigation and persist it."""
    if not ObjectId.is_valid(analysis_id):
        raise HTTPException(status_code=400, detail="Invalid analysis ID.")

    user_id = str(user_doc["_id"])
    query: Dict[str, Any] = {"_id": ObjectId(analysis_id), "user_id": user_id}
    if expected_module:
        query["module_type"] = expected_module

    analysis_doc = await db["analyses"].find_one(query)
    if not analysis_doc:
        raise HTTPException(status_code=404, detail="Analysis record not found.")

    if analysis_doc.get("status") != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please run and complete the AI analysis before generating a report.",
        )

    module_type = analysis_doc["module_type"]

    # Return existing report if already generated for this analysis
    existing_report_id = analysis_doc.get("report_id")
    if existing_report_id:
        existing_doc = await db["reports"].find_one(
            {"report_id": existing_report_id, "user_id": user_id}
        )
        if existing_doc:
            return serialize_report(existing_doc)

    now = datetime.now(timezone.utc)
    prefix = REPORT_PREFIXES[module_type]
    report_code = f"{prefix}-{now.strftime('%y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    pdf_bytes = _render_pdf_bytes(analysis_doc, user_doc, report_code, now)
    with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf_doc:
        total_pages = pdf_doc.page_count

    stored_pdf_name, _ = save_report_pdf(pdf_bytes, report_code, module_type)

    base_stem = Path(analysis_doc["original_filename"]).stem.replace("_", " ").replace("-", " ").strip()
    report_name = f"{MODULE_LABELS[module_type]} Report - {base_stem or analysis_doc['original_filename']}"

    report_doc = {
        "user_id": user_id,
        "report_id": report_code,
        "report_name": report_name,
        "analysis_type": module_type,
        "analysis_id": str(analysis_doc["_id"]),
        "source_filename": analysis_doc["original_filename"],
        "source_category": analysis_doc.get("category", "images"),
        "source_stored_filename": analysis_doc.get("stored_filename"),
        "source_file_size": analysis_doc.get("file_size"),
        "stored_filename": stored_pdf_name,
        "file_size": len(pdf_bytes),
        "total_pages": total_pages,
        "status": "Completed",
        "assessment": analysis_doc.get("final_assessment") or "Completed",
        "generated_at": now,
        "created_at": now,
    }
    res = await db["reports"].insert_one(report_doc)
    report_doc["_id"] = res.inserted_id

    await db["analyses"].update_one(
        {"_id": analysis_doc["_id"]},
        {"$set": {"report_id": report_code, "updated_at": now}},
    )

    return serialize_report(report_doc)
