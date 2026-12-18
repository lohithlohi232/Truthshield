"""Centralized Google Gemini API client with key rotation, fallback, and strict validation."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from google import genai
from google.genai import types

from app.core.config import settings
from app.core.security import decrypt_secret
from app.models.constants import ASSESSMENT_LABELS

logger = logging.getLogger("truthshield.gemini")


class GeminiServiceError(Exception):
    """Raised when Gemini API calls fail or no valid key is available."""

    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _classify_gemini_error(exc: Exception) -> Tuple[str, bool]:
    """Return (user_friendly_message, should_try_fallback)."""
    raw = str(exc)
    lower = raw.lower()
    if "api_key_invalid" in lower or "api key not valid" in lower or "401" in lower or "403" in lower:
        return "Gemini API key is invalid or unauthorized.", True
    if "resource_exhausted" in lower or "429" in lower or "quota" in lower or "rate limit" in lower:
        return "Gemini API quota or rate limit exceeded.", True
    if "timeout" in lower or "timed out" in lower or "connect" in lower or "unavailable" in lower or "503" in lower:
        return "Gemini API service is temporarily unreachable or timed out.", True
    return f"Gemini API error: {raw[:240]}", True


async def resolve_user_keys(db: Any, user_id: str) -> Tuple[Optional[str], Optional[str]]:
    """Return (primary_env_key, decrypted_user_custom_key)."""
    primary = settings.GEMINI_API_KEY or None
    custom: Optional[str] = None
    doc = await db["user_settings"].find_one({"user_id": user_id})
    if doc and doc.get("encrypted_custom_gemini_key"):
        custom = decrypt_secret(doc["encrypted_custom_gemini_key"])
    return primary, custom


def _ordered_key_candidates(
    primary_key: Optional[str], custom_key: Optional[str]
) -> List[Tuple[str, str]]:
    """Build ordered list of (source_label, api_key) pairs for fallback execution."""
    candidates: List[Tuple[str, str]] = []
    if primary_key:
        candidates.append(("primary", primary_key))
    if custom_key:
        candidates.append(("custom", custom_key))
    return candidates


def test_gemini_api_key(api_key: str) -> Tuple[bool, str]:
    """Verify a Gemini API key against the live Google Gemini API."""
    cleaned = (api_key or "").strip()
    if not cleaned:
        return False, "API key is empty."
    try:
        client = genai.Client(
            api_key=cleaned,
            http_options=types.HttpOptions(timeout=15000),
        )
        models_iter = client.models.list(config={"page_size": 5})
        first_model = next(iter(models_iter), None)
        if first_model is None:
            return False, "Connected to Gemini, but no accessible models were returned for this key."
        return True, "Connected (API key verified; remaining quota is not exposed by provider)"
    except Exception as exc:
        msg, _ = _classify_gemini_error(exc)
        return False, msg


async def check_gemini_connection_status(
    db: Any, user_id: str
) -> Dict[str, Any]:
    """Inspect real connectivity of Primary (.env) and Backup/Custom Gemini API keys."""
    primary_key, custom_key = await resolve_user_keys(db, user_id)

    primary_connected = False
    primary_message = "Primary Gemini API key is not configured in backend/.env."
    if primary_key:
        primary_connected, primary_message = test_gemini_api_key(primary_key)

    custom_connected = False
    custom_message = "No backup/custom Gemini API key configured."
    if custom_key:
        custom_connected, custom_message = test_gemini_api_key(custom_key)

    overall_connected = primary_connected or custom_connected
    if primary_connected:
        active_source = "primary"
        overall_message = primary_message
    elif custom_connected:
        active_source = "custom"
        overall_message = custom_message
    else:
        active_source = "none"
        overall_message = (
            primary_message if primary_key else custom_message
        )

    return {
        "connected": overall_connected,
        "status_label": "Connected" if overall_connected else "Disconnected",
        "message": overall_message,
        "active_source": active_source,
        "primary": {
            "configured": bool(primary_key),
            "connected": primary_connected,
            "status_label": "Connected" if primary_connected else "Disconnected",
            "message": primary_message,
        },
        "custom": {
            "configured": bool(custom_key),
            "connected": custom_connected,
            "status_label": "Connected" if custom_connected else "Disconnected",
            "message": custom_message,
        },
    }


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Parse JSON from Gemini response, stripping accidental markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object from Gemini response.")
    return parsed


def _normalize_assessment(value: Any) -> str:
    """Ensure final assessment strictly matches one of the three mandated labels."""
    if not isinstance(value, str):
        return "Inconclusive"
    lowered = value.strip().lower()
    for label in ASSESSMENT_LABELS:
        if lowered == label.lower():
            return label
    if "suspicious" in lowered and "no obvious" not in lowered:
        return "Potentially Suspicious"
    if "no obvious" in lowered or "no suspicious" in lowered:
        return "No Obvious Suspicious Indicators Found"
    return "Inconclusive"


def _ensure_string_list(value: Any, fallback_msg: str) -> List[str]:
    if isinstance(value, list):
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        if cleaned:
            return cleaned
    elif isinstance(value, str) and value.strip():
        return [value.strip()]
    return [fallback_msg]


async def _generate_with_fallback(
    db: Any,
    user_id: str,
    contents: List[Any],
    system_instruction: str,
) -> Tuple[Dict[str, Any], str]:
    """Execute Gemini generate_content using primary key with automatic fallback to custom key."""
    primary_key, custom_key = await resolve_user_keys(db, user_id)
    candidates = _ordered_key_candidates(primary_key, custom_key)

    if not candidates:
        raise GeminiServiceError(
            "No Gemini API key is configured. Please configure GEMINI_API_KEY in backend/.env "
            "or add a validated custom Gemini API key in Settings.",
            status_code=503,
        )

    errors: List[str] = []
    for source, api_key in candidates:
        for attempt in range(3):
            try:
                client = genai.Client(
                    api_key=api_key,
                    http_options=types.HttpOptions(timeout=60000),
                )
                response = client.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type="application/json",
                        temperature=0.2,
                    ),
                )
                if not response or not response.text:
                    raise GeminiServiceError("Gemini returned an empty response.", status_code=502)
                parsed = _extract_json_object(response.text)
                return parsed, source
            except json.JSONDecodeError as exc:
                logger.warning("Gemini (%s) returned non-JSON output: %s", source, exc)
                errors.append(f"{source}: invalid structured response format")
                break
            except GeminiServiceError:
                raise
            except Exception as exc:
                friendly, should_fallback = _classify_gemini_error(exc)
                if attempt < 2 and "temporarily unreachable" in friendly.lower():
                    logger.warning("Gemini (%s) transient error; retrying (%d/3): %s", source, attempt + 1, friendly)
                    await asyncio.sleep(2.0)
                    continue
                logger.warning("Gemini (%s) failed: %s", source, friendly)
                errors.append(f"{source}: {friendly}")
                if not should_fallback:
                    return {}, source
                break

    combined = " | ".join(errors)
    raise GeminiServiceError(
        f"All configured Gemini API keys failed ({combined}). Please check Settings and provide a working API key.",
        status_code=503,
    )


async def analyze_image_with_gemini(
    db: Any,
    user_id: str,
    image_path: Path,
    mime_type: str,
    metadata: Dict[str, Any],
) -> Tuple[Dict[str, Any], str]:
    """Perform preliminary AI visual screening on an uploaded image."""
    image_bytes = image_path.read_bytes()
    system_instruction = (
        "You are an AI-assisted digital forensics preliminary screening assistant. "
        "Examine the provided image carefully for visual indicators of AI generation, editing, "
        "compositing, or manipulation. Never provide probability percentages or confidence scores. "
        "Never claim definitive forensic proof. Output ONLY valid JSON matching the requested schema."
    )
    prompt = f"""Perform preliminary digital forensics visual screening on this image.

Programmatically Extracted Metadata (separate from visual observation):
- Filename: {metadata.get('filename')}
- Format: {metadata.get('format')}
- Dimensions: {metadata.get('dimensions')}
- Capture Date (EXIF): {metadata.get('capture_date')}
- Editing Software (EXIF): {metadata.get('editing_software')}
- GPS Data (EXIF): {metadata.get('gps_info')}

Return a JSON object with EXACTLY these keys:
{{
  "image_overview": "Concise neutral description of what the image depicts.",
  "ai_generated_indicators": "Observations regarding possible synthetic/AI-generated visual traits (skin/hair/surface textures, repeating patterns, typography/finger/edge artifacts) or state if none observed.",
  "manipulation_indicators": "Observations regarding possible splicing, cloning, retouching, blurring, or boundary artifacts, or state if none observed.",
  "visual_inconsistencies": "Observations regarding lighting direction, shadows, perspective, reflections, noise grain consistency, or compression anomalies.",
  "ai_screening_findings": ["Bullet finding 1", "Bullet finding 2"],
  "suspicious_indicators": ["Specific indicator or 'No obvious suspicious visual indicators observed during preliminary screening.'"],
  "supporting_explanation": "Clear explanation linking visual observations without claiming certainty or using percentages.",
  "final_assessment": "MUST be exactly one of: 'Potentially Suspicious', 'No Obvious Suspicious Indicators Found', or 'Inconclusive'",
  "limitations": "Clear statement that AI visual screening provides preliminary observations only and cannot serve as definitive forensic proof of authenticity or tampering."
}}"""

    contents = [
        types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
        prompt,
    ]
    raw, key_source = await _generate_with_fallback(db, user_id, contents, system_instruction)

    structured = {
        "image_overview": str(raw.get("image_overview") or "Not Available").strip(),
        "ai_generated_indicators": str(raw.get("ai_generated_indicators") or "No specific observations recorded.").strip(),
        "manipulation_indicators": str(raw.get("manipulation_indicators") or "No specific observations recorded.").strip(),
        "visual_inconsistencies": str(raw.get("visual_inconsistencies") or "No specific observations recorded.").strip(),
        "ai_screening_findings": _ensure_string_list(
            raw.get("ai_screening_findings"),
            "Preliminary visual inspection completed.",
        ),
        "suspicious_indicators": _ensure_string_list(
            raw.get("suspicious_indicators"),
            "No obvious suspicious visual indicators observed during preliminary screening.",
        ),
        "supporting_explanation": str(raw.get("supporting_explanation") or "See screening findings above.").strip(),
        "final_assessment": _normalize_assessment(raw.get("final_assessment")),
        "limitations": str(
            raw.get("limitations")
            or "AI-assisted visual screening provides preliminary observations only and does not constitute definitive forensic proof of authenticity or manipulation."
        ).strip(),
    }
    return structured, key_source


async def analyze_document_with_gemini(
    db: Any,
    user_id: str,
    metadata: Dict[str, Any],
    extracted_text: str,
    page_images: List[bytes],
) -> Tuple[Dict[str, Any], str]:
    """Perform preliminary AI screening on an uploaded document's content, layout, and metadata."""
    system_instruction = (
        "You are an AI-assisted digital document screening assistant. "
        "Examine the document text, programmatic metadata, and any rendered page previews for "
        "text inconsistencies, formatting anomalies, suspicious content patterns, or metadata discrepancies. "
        "Never claim that AI can conclusively prove document tampering. Never output percentage probabilities. "
        "Output ONLY valid JSON matching the requested schema."
    )
    truncated_text = extracted_text[:18000] if extracted_text else "[No extractable text found in document.]"
    prompt = f"""Perform preliminary document screening on the uploaded document.

Programmatically Extracted Document Metadata:
- Filename: {metadata.get('filename')}
- Format: {metadata.get('format')}
- File Size: {metadata.get('file_size_formatted')}
- Page Count: {metadata.get('page_count')}
- Title: {metadata.get('title')}
- Author: {metadata.get('author')}
- Creation Date: {metadata.get('creation_date')}
- Modification Date: {metadata.get('modification_date')}
- Software/Producer: {metadata.get('software')}
- Additional Properties: {json.dumps(metadata.get('additional_properties', {}))}

Extracted Document Text (truncated if long):
\"\"\"
{truncated_text}
\"\"\"

Return a JSON object with EXACTLY these keys:
{{
  "document_overview": "Summary of the document's apparent purpose, structure, and contents.",
  "possible_tampering_indicators": "Preliminary observations on any unusual edits, mismatched dates/numbers, or structural irregularities, or state none observed.",
  "text_formatting_inconsistencies": "Observations on font/layout shifts (if visible in page previews), phrasing/date/numbering discrepancies, or structural anomalies.",
  "metadata_inconsistencies": "Comparison of extracted metadata fields (e.g., creation vs modification dates, software tags, missing/unusual properties) against content.",
  "ai_screening_findings": ["Finding 1", "Finding 2"],
  "suspicious_indicators": ["Specific indicator or 'No obvious suspicious document indicators observed during preliminary screening.'"],
  "supporting_explanation": "Clear rationale for the preliminary observations without claiming forensic certainty.",
  "final_assessment": "MUST be exactly one of: 'Potentially Suspicious', 'No Obvious Suspicious Indicators Found', or 'Inconclusive'",
  "limitations": "Explicitly note that AI document screening is preliminary and cannot conclusively prove document authenticity or tampering."
}}"""

    contents: List[Any] = []
    for png_bytes in page_images[:2]:
        contents.append(types.Part.from_bytes(data=png_bytes, mime_type="image/png"))
    contents.append(prompt)

    raw, key_source = await _generate_with_fallback(db, user_id, contents, system_instruction)

    structured = {
        "document_overview": str(raw.get("document_overview") or "Not Available").strip(),
        "possible_tampering_indicators": str(raw.get("possible_tampering_indicators") or "No specific indicators observed.").strip(),
        "text_formatting_inconsistencies": str(raw.get("text_formatting_inconsistencies") or "No obvious inconsistencies observed.").strip(),
        "metadata_inconsistencies": str(raw.get("metadata_inconsistencies") or "No obvious metadata inconsistencies observed.").strip(),
        "ai_screening_findings": _ensure_string_list(
            raw.get("ai_screening_findings"),
            "Preliminary document screening completed.",
        ),
        "suspicious_indicators": _ensure_string_list(
            raw.get("suspicious_indicators"),
            "No obvious suspicious document indicators observed during preliminary screening.",
        ),
        "supporting_explanation": str(raw.get("supporting_explanation") or "See screening findings above.").strip(),
        "final_assessment": _normalize_assessment(raw.get("final_assessment")),
        "limitations": str(
            raw.get("limitations")
            or "AI-assisted document screening provides preliminary observations only and cannot conclusively prove document tampering or authenticity."
        ).strip(),
    }
    return structured, key_source


async def investigate_image_with_gemini(
    db: Any,
    user_id: str,
    image_path: Path,
    mime_type: str,
    metadata: Dict[str, Any],
) -> Tuple[Dict[str, Any], str]:
    """Perform structured scene-level investigative examination on a suspicious image."""
    image_bytes = image_path.read_bytes()
    system_instruction = (
        "You are an AI-assisted visual scene documentation assistant supporting preliminary "
        "digital image investigation. Describe ONLY clearly visible characteristics. "
        "Do NOT identify people, guess names/identities, or present assumptions as verified facts. "
        "Clearly distinguish direct visible observations from AI-generated interpretations and possible leads. "
        "Do NOT claim official law enforcement, CBI, or certified forensic authority. "
        "Output ONLY valid JSON matching the requested schema."
    )
    prompt = f"""Examine this image for a structured preliminary investigation report.

Programmatically Extracted File Context:
- Filename: {metadata.get('filename')}
- Format: {metadata.get('format')}
- Dimensions: {metadata.get('dimensions')}
- Capture Date (EXIF): {metadata.get('capture_date')}
- GPS Data (EXIF): {metadata.get('gps_info')}

Return a JSON object with EXACTLY these keys:
{{
  "scene_description": "Objective overview of the visible scene.",
  "environment_and_surroundings": "Setting, lighting, weather/time-of-day cues (described cautiously), indoor/outdoor context, and background.",
  "visible_objects": ["Visible object 1 with position/appearance", "Visible object 2"],
  "people_visible_characteristics": "Describe ONLY visible clothing, posture, approximate visible actions, or explicitly state 'No people are visible in the image.' Never identify anyone.",
  "relevant_visual_evidence": ["Visible detail or potential evidence item 1", "Detail 2"],
  "relationships_between_elements": "Spatial and contextual relationships observable between objects, surfaces, or areas in the frame.",
  "unusual_or_suspicious_elements": ["Any displaced, damaged, inconsistent, or notable element visible in the scene"],
  "possible_investigation_leads": ["Cautious, non-conclusive lead 1 for human investigators to verify", "Lead 2"],
  "further_examination_recommendations": ["Recommended next verification step 1", "Step 2"],
  "overall_assessment_summary": "Brief neutral summary of whether visible leads warrant further human investigation (preliminary only).",
  "investigation_limitations": "Explicit statement that observations are AI-generated preliminary leads from visible pixels only, not verified facts or forensic proof."
}}"""

    contents = [
        types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
        prompt,
    ]
    raw, key_source = await _generate_with_fallback(db, user_id, contents, system_instruction)

    structured = {
        "scene_description": str(raw.get("scene_description") or "Not Available").strip(),
        "environment_and_surroundings": str(raw.get("environment_and_surroundings") or "Not Available").strip(),
        "visible_objects": _ensure_string_list(raw.get("visible_objects"), "No distinct objects itemized."),
        "people_visible_characteristics": str(
            raw.get("people_visible_characteristics") or "No people are visible in the image."
        ).strip(),
        "relevant_visual_evidence": _ensure_string_list(
            raw.get("relevant_visual_evidence"),
            "No specific items highlighted beyond general scene contents.",
        ),
        "relationships_between_elements": str(raw.get("relationships_between_elements") or "Not Available").strip(),
        "unusual_or_suspicious_elements": _ensure_string_list(
            raw.get("unusual_or_suspicious_elements"),
            "No obviously unusual elements identified.",
        ),
        "possible_investigation_leads": _ensure_string_list(
            raw.get("possible_investigation_leads"),
            "Corroborate source provenance and surrounding context independently.",
        ),
        "further_examination_recommendations": _ensure_string_list(
            raw.get("further_examination_recommendations"),
            "Perform independent metadata and chain-of-custody verification.",
        ),
        "overall_assessment_summary": str(
            raw.get("overall_assessment_summary")
            or "Preliminary visual examination completed; findings require human verification."
        ).strip(),
        "investigation_limitations": str(
            raw.get("investigation_limitations")
            or "AI-generated observations are preliminary investigative leads based strictly on visible image characteristics, not verified facts or certified forensic proof."
        ).strip(),
    }
    return structured, key_source
