"""Shared constants and enums for TruthShield AI."""

ASSESSMENT_LABELS = (
    "Potentially Suspicious",
    "No Obvious Suspicious Indicators Found",
    "Inconclusive",
)

MODULE_IMAGE_ANALYSIS = "image_analysis"
MODULE_DOCUMENT_ANALYSIS = "document_analysis"
MODULE_IMAGE_INVESTIGATION = "image_investigation"

MODULE_LABELS = {
    MODULE_IMAGE_ANALYSIS: "Image Analysis",
    MODULE_DOCUMENT_ANALYSIS: "Document Analysis",
    MODULE_IMAGE_INVESTIGATION: "Image Investigation",
}

REPORT_PREFIXES = {
    MODULE_IMAGE_ANALYSIS: "RPT-IA",
    MODULE_DOCUMENT_ANALYSIS: "RPT-DA",
    MODULE_IMAGE_INVESTIGATION: "RPT-II",
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
IMAGE_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
}

DOCUMENT_EXTENSIONS = {".pdf", ".doc", ".docx"}
DOCUMENT_MIME_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",  # some browsers send octet-stream for .doc
}
