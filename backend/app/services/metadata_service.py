"""Programmatic metadata extraction for images and documents (PDF, DOCX, DOC)."""

from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pymupdf as fitz
import olefile
from docx import Document as DocxDocument
from PIL import ExifTags, Image


def format_file_size(num_bytes: int) -> str:
    """Format byte count into a human-readable string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _dms_to_decimal(dms: Any, ref: str) -> Optional[float]:
    """Convert EXIF GPS DMS rational tuple to signed decimal degrees."""
    try:
        degrees = float(dms[0])
        minutes = float(dms[1])
        seconds = float(dms[2])
        decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
        if ref in ("S", "W"):
            decimal = -decimal
        return round(decimal, 6)
    except Exception:
        return None


def _safe_str(value: Any, max_len: int = 240) -> str:
    """Convert EXIF/metadata value safely to clean display string."""
    if isinstance(value, bytes):
        try:
            text = value.decode("utf-8", errors="replace").strip("\x00 ").strip()
        except Exception:
            text = f"<{len(value)} bytes>"
    else:
        text = str(value).strip("\x00 ").strip()
    if len(text) > max_len:
        return text[: max_len - 3] + "..."
    return text


def extract_image_metadata(
    file_path: Path, original_filename: str, file_size: int
) -> Dict[str, Any]:
    """Extract programmatic image metadata using Pillow without inventing missing values."""
    with Image.open(file_path) as img:
        img_format = (img.format or file_path.suffix.lstrip(".")).upper()
        width, height = img.size
        color_mode = img.mode or "Not Available"

        exif_details: Dict[str, str] = {}
        capture_date = "Not Available"
        editing_software = "Not Available"
        camera_make = ""
        camera_model = ""
        gps_info = "Not Available"

        # Check PNG/WEBP info chunks
        for key in ("Software", "software", "Creation Time", "Comment"):
            if key in img.info and img.info[key]:
                val = _safe_str(img.info[key])
                if key.lower() == "software" and editing_software == "Not Available":
                    editing_software = val
                elif val:
                    exif_details[key] = val

        raw_exif = img.getexif()
        if raw_exif:
            for tag_id, value in raw_exif.items():
                tag_name = ExifTags.TAGS.get(tag_id, f"Tag_{tag_id}")
                if tag_name in ("MakerNote", "UserComment") and isinstance(value, bytes) and len(value) > 128:
                    exif_details[tag_name] = f"<Binary data: {len(value)} bytes>"
                    continue
                if tag_name == "GPSInfo":
                    continue
                cleaned = _safe_str(value)
                if cleaned:
                    exif_details[tag_name] = cleaned

            # Extract nested Exif IFD (DateTimeOriginal, etc.)
            try:
                exif_ifd = raw_exif.get_ifd(ExifTags.IFD.Exif)
                for tag_id, value in exif_ifd.items():
                    tag_name = ExifTags.TAGS.get(tag_id, f"ExifTag_{tag_id}")
                    if tag_name == "MakerNote" and isinstance(value, bytes):
                        continue
                    cleaned = _safe_str(value)
                    if cleaned:
                        exif_details[tag_name] = cleaned
            except Exception:
                pass

            # Extract GPS IFD
            try:
                gps_ifd = raw_exif.get_ifd(ExifTags.IFD.GPSInfo)
                if gps_ifd:
                    gps_decoded = {
                        ExifTags.GPSTAGS.get(k, str(k)): v for k, v in gps_ifd.items()
                    }
                    lat = _dms_to_decimal(
                        gps_decoded.get("GPSLatitude"),
                        str(gps_decoded.get("GPSLatitudeRef", "N")),
                    )
                    lon = _dms_to_decimal(
                        gps_decoded.get("GPSLongitude"),
                        str(gps_decoded.get("GPSLongitudeRef", "E")),
                    )
                    if lat is not None and lon is not None:
                        gps_info = f"{lat}, {lon}"
                        exif_details["GPSCoordinates"] = gps_info
            except Exception:
                pass

            capture_date = (
                exif_details.get("DateTimeOriginal")
                or exif_details.get("DateTimeDigitized")
                or exif_details.get("DateTime")
                or "Not Available"
            )
            if exif_details.get("Software"):
                editing_software = exif_details["Software"]
            camera_make = exif_details.get("Make", "")
            camera_model = exif_details.get("Model", "")

        camera_info = (
            f"{camera_make} {camera_model}".strip()
            if (camera_make or camera_model)
            else "Not Available"
        )

    return {
        "filename": original_filename,
        "format": img_format,
        "file_size": file_size,
        "file_size_formatted": format_file_size(file_size),
        "dimensions": f"{width} x {height} px",
        "width": width,
        "height": height,
        "color_mode": color_mode,
        "capture_date": capture_date,
        "gps_info": gps_info,
        "editing_software": editing_software,
        "camera_model": camera_info,
        "has_exif": len(exif_details) > 0,
        "exif_details": exif_details,
    }


def _parse_pdf_date(raw: Optional[str]) -> str:
    """Parse PDF D:YYYYMMDDHHmmSS dates into ISO-like readable timestamps."""
    if not raw or not raw.strip():
        return "Not Available"
    cleaned = raw.strip()
    if cleaned.startswith("D:"):
        cleaned = cleaned[2:]
    match = re.match(r"^(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?", cleaned)
    if not match:
        return raw.strip()
    parts = [int(p) if p else 1 for p in match.groups()[:3]]
    time_parts = [int(p) if p else 0 for p in match.groups()[3:]]
    try:
        dt = datetime(parts[0], parts[1], parts[2], time_parts[0], time_parts[1], time_parts[2])
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return raw.strip()


def _format_dt(dt: Optional[datetime]) -> str:
    if dt is None:
        return "Not Available"
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M:%S UTC")


def _find_soffice() -> Optional[str]:
    """Locate LibreOffice executable if installed on Windows/Linux."""
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return None


def _extract_ole_doc_text_fallback(data: bytes) -> str:
    """Best-effort clean text extraction from legacy binary Word OLE stream."""
    chunks: List[str] = []
    # Extract UTF-16LE readable runs (common in Word 97-2003)
    utf16_matches = re.findall(rb"(?:[\x20-\x7e\r\n\t]\x00){6,}", data)
    for m in utf16_matches:
        try:
            decoded = m.decode("utf-16-le", errors="ignore").strip()
            if decoded and not decoded.startswith("Microsoft") and len(decoded) >= 6:
                chunks.append(decoded)
        except Exception:
            pass

    # Extract ASCII readable runs if UTF-16 yielded very little
    if sum(len(c) for c in chunks) < 80:
        ascii_matches = re.findall(rb"[\x20-\x7e]{8,}", data)
        for m in ascii_matches:
            decoded = m.decode("ascii", errors="ignore").strip()
            if decoded and not any(
                noise in decoded
                for noise in ("Root Entry", "WordDocument", "SummaryInformation", "1Table", "0Table")
            ):
                chunks.append(decoded)

    # Deduplicate adjacent identical fragments
    deduped: List[str] = []
    seen = set()
    for chunk in chunks:
        if chunk not in seen:
            seen.add(chunk)
            deduped.append(chunk)
    return "\n".join(deduped).strip()


def extract_document_metadata_and_content(
    file_path: Path, original_filename: str, file_size: int, ext: str
) -> Tuple[Dict[str, Any], str, List[bytes]]:
    """Extract programmatic metadata, text, and optional page images for PDF, DOCX, or DOC."""
    ext = ext.lower()
    base_meta: Dict[str, Any] = {
        "filename": original_filename,
        "format": ext.lstrip(".").upper(),
        "file_size": file_size,
        "file_size_formatted": format_file_size(file_size),
        "page_count": "Not Available",
        "title": "Not Available",
        "author": "Not Available",
        "creation_date": "Not Available",
        "modification_date": "Not Available",
        "software": "Not Available",
        "additional_properties": {},
    }
    page_images: List[bytes] = []
    extracted_text = ""

    if ext == ".pdf":
        with fitz.open(file_path) as pdf:
            meta = pdf.metadata or {}
            base_meta["page_count"] = pdf.page_count
            base_meta["title"] = (meta.get("title") or "").strip() or "Not Available"
            base_meta["author"] = (meta.get("author") or "").strip() or "Not Available"
            base_meta["creation_date"] = _parse_pdf_date(meta.get("creationDate"))
            base_meta["modification_date"] = _parse_pdf_date(meta.get("modDate"))
            creator = (meta.get("creator") or "").strip()
            producer = (meta.get("producer") or "").strip()
            software_parts = [p for p in (creator, producer) if p]
            base_meta["software"] = " / ".join(dict.fromkeys(software_parts)) or "Not Available"
            base_meta["additional_properties"] = {
                k: v
                for k, v in {
                    "Subject": (meta.get("subject") or "").strip(),
                    "Keywords": (meta.get("keywords") or "").strip(),
                    "PDF Format": (meta.get("format") or "").strip(),
                    "Encrypted": str(pdf.is_encrypted),
                }.items()
                if v
            }

            text_parts: List[str] = []
            for idx, page in enumerate(pdf):
                page_txt = page.get_text("text").strip()
                if page_txt:
                    text_parts.append(f"--- Page {idx + 1} ---\n{page_txt}")
                if idx < 2:
                    pix = page.get_pixmap(dpi=110)
                    page_images.append(pix.tobytes("png"))
            extracted_text = "\n\n".join(text_parts).strip()

    elif ext == ".docx":
        doc = DocxDocument(file_path)
        props = doc.core_properties
        base_meta["title"] = (props.title or "").strip() or "Not Available"
        base_meta["author"] = (props.author or "").strip() or "Not Available"
        base_meta["creation_date"] = _format_dt(props.created)
        base_meta["modification_date"] = _format_dt(props.modified)

        # Read docProps/app.xml if present for page count and creating software
        try:
            with zipfile.ZipFile(file_path, "r") as zf:
                if "docProps/app.xml" in zf.namelist():
                    xml_data = zf.read("docProps/app.xml")
                    root = ET.fromstring(xml_data)
                    ns = {"ep": "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"}
                    app_el = root.find("ep:Application", ns)
                    pages_el = root.find("ep:Pages", ns)
                    if app_el is not None and app_el.text:
                        base_meta["software"] = app_el.text.strip()
                    if pages_el is not None and pages_el.text and pages_el.text.isdigit():
                        base_meta["page_count"] = int(pages_el.text)
        except Exception:
            pass

        extra_props: Dict[str, str] = {}
        if props.last_modified_by:
            extra_props["Last Modified By"] = props.last_modified_by.strip()
        if props.subject:
            extra_props["Subject"] = props.subject.strip()
        if props.keywords:
            extra_props["Keywords"] = props.keywords.strip()
        if props.revision is not None:
            extra_props["Revision"] = str(props.revision)
        extra_props["Paragraph Count"] = str(len(doc.paragraphs))
        extra_props["Table Count"] = str(len(doc.tables))
        base_meta["additional_properties"] = extra_props

        lines: List[str] = []
        for para in doc.paragraphs:
            txt = para.text.strip()
            if txt:
                lines.append(txt)
        for t_idx, table in enumerate(doc.tables, start=1):
            table_rows = []
            for row in table.rows:
                row_vals = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                if any(row_vals):
                    table_rows.append(" | ".join(row_vals))
            if table_rows:
                lines.append(f"[Table {t_idx}]\n" + "\n".join(table_rows))
        extracted_text = "\n\n".join(lines).strip()

    elif ext == ".doc":
        with olefile.OleFileIO(file_path) as ole:
            meta = ole.get_metadata()
            base_meta["title"] = _safe_str(meta.title) if meta.title else "Not Available"
            base_meta["author"] = _safe_str(meta.author) if meta.author else "Not Available"
            base_meta["creation_date"] = _format_dt(meta.create_time)
            base_meta["modification_date"] = _format_dt(meta.last_saved_time)
            base_meta["software"] = (
                _safe_str(meta.creating_application)
                if meta.creating_application
                else "Not Available"
            )
            if meta.num_pages:
                base_meta["page_count"] = int(meta.num_pages)

            extra_props = {}
            if meta.last_saved_by:
                extra_props["Last Saved By"] = _safe_str(meta.last_saved_by)
            if meta.subject:
                extra_props["Subject"] = _safe_str(meta.subject)
            if meta.keywords:
                extra_props["Keywords"] = _safe_str(meta.keywords)

            # Try LibreOffice conversion first when available
            soffice_bin = _find_soffice()
            if soffice_bin:
                try:
                    with tempfile.TemporaryDirectory() as tmpdir:
                        subprocess.run(
                            [
                                soffice_bin,
                                "--headless",
                                "--convert-to",
                                "txt:Text",
                                "--outdir",
                                tmpdir,
                                str(file_path),
                            ],
                            check=True,
                            capture_output=True,
                            timeout=30,
                        )
                        txt_files = list(Path(tmpdir).glob("*.txt"))
                        if txt_files:
                            extracted_text = txt_files[0].read_text(
                                encoding="utf-8", errors="replace"
                            ).strip()
                            extra_props["DOC Extraction Method"] = "LibreOffice Headless Converter"
                except Exception as exc:
                    extra_props["Converter Warning"] = (
                        f"LibreOffice conversion failed ({exc}); used OLE fallback."
                    )
            else:
                extra_props["DOC Extraction Method"] = (
                    "OLE2 binary stream fallback (LibreOffice converter not installed)"
                )

            if not extracted_text and ole.exists("WordDocument"):
                raw_word_stream = ole.openstream("WordDocument").read()
                extracted_text = _extract_ole_doc_text_fallback(raw_word_stream)
            if not extracted_text:
                extracted_text = _extract_ole_doc_text_fallback(file_path.read_bytes())

            base_meta["additional_properties"] = extra_props

    return base_meta, extracted_text, page_images
