import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  Cpu,
  Eye,
  FileCheck,
  FileText,
  Image as ImageIcon,
  Info,
  Loader2,
  Play,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import AlertBanner from "../components/common/AlertBanner";
import AssessmentBadge from "../components/common/AssessmentBadge";
import Modal from "../components/common/Modal";
import WorkflowCard from "../components/common/WorkflowCard";
import DropzoneUpload from "../components/upload/DropzoneUpload";
import { analysisService } from "../services/analysisService";
import { getErrorMessage } from "../services/api";

export default function ImageAnalysis() {
  const navigate = useNavigate();

  const [record, setRecord] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [fullSizeOpen, setFullSizeOpen] = useState(false);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleUpload = async (file) => {
    setError("");
    setSuccessMsg("");
    setUploading(true);
    try {
      const uploaded = await analysisService.uploadImageAnalysis(file);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      const blobUrl = await analysisService.fetchImageAnalysisFileUrl(uploaded.id);
      setPreviewUrl(blobUrl);
      setRecord(uploaded);
      setSuccessMsg("Image uploaded and metadata extracted successfully.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to upload image."));
    } finally {
      setUploading(false);
    }
  };

  const handleStartAnalysis = async () => {
    if (!record) return;
    setError("");
    setSuccessMsg("");
    setAnalyzing(true);
    try {
      const updated = await analysisService.runImageAnalysis(record.id);
      setRecord(updated);
      setSuccessMsg("Preliminary Gemini AI visual screening completed.");
    } catch (err) {
      setError(getErrorMessage(err, "Gemini AI screening failed."));
    } finally {
      setAnalyzing(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!record) return;
    setError("");
    setGeneratingReport(true);
    try {
      const report = await analysisService.generateImageAnalysisReport(record.id);
      navigate(`/reports?selected=${encodeURIComponent(report.report_id)}`);
    } catch (err) {
      setError(getErrorMessage(err, "Failed to generate PDF report."));
      setGeneratingReport(false);
    }
  };

  const handleRemove = async () => {
    if (!record) return;
    setError("");
    setSuccessMsg("");
    try {
      await analysisService.deleteImageAnalysis(record.id);
    } catch {
      // Clear local UI state even if record was already removed
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl("");
    setRecord(null);
  };

  const meta = record?.metadata || {};
  const screening = record?.screening_result || null;
  const exifEntries = Object.entries(meta.exif_details || {});

  const workflowSteps = [
    { label: "Upload Image", icon: Upload, done: Boolean(record), active: !record },
    { label: "Extract Metadata", icon: FileText, done: Boolean(record), active: false },
    {
      label: "Gemini AI Screening",
      icon: Sparkles,
      done: Boolean(screening),
      active: Boolean(record) && !screening,
    },
    {
      label: "Generate PDF Report",
      icon: FileCheck,
      done: Boolean(record?.report_id),
      active: Boolean(screening) && !record?.report_id,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-teal-600 text-white flex items-center justify-center shadow-xs">
          <ImageIcon className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Image Analysis</h1>
          <p className="text-sm text-slate-500">
            Screen uploaded images for potential AI-generated or manipulated visual indicators.
          </p>
        </div>
      </div>

      <AlertBanner type="error" message={error} onDismiss={() => setError("")} />
      <AlertBanner type="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

      {/* Top Upload + Workflow Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6">
          <DropzoneUpload
            title="Upload an image"
            subtitle="JPG, JPEG, PNG, WEBP • Max 10 MB"
            buttonLabel="Choose Image"
            accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
            uploading={uploading}
            onFileSelected={handleUpload}
          />
        </div>
        <div className="lg:col-span-6">
          <WorkflowCard title="Analysis Workflow" steps={workflowSteps} />
        </div>
      </div>

      {/* Main 3-Card Workspace */}
      {!record ? (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-10 text-center text-slate-500">
          <ImageIcon className="w-10 h-10 text-slate-300 mx-auto mb-2" />
          <p className="text-sm font-medium text-slate-700">No image uploaded yet</p>
          <p className="text-xs text-slate-400 mt-1">
            Select a JPG, JPEG, PNG, or WEBP file above to inspect metadata and run AI visual screening.
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Uploaded Image Card */}
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center gap-2 text-sm font-bold text-slate-900 mb-3">
                  <ImageIcon className="w-4 h-4 text-teal-600" />
                  <span>Uploaded Image</span>
                </div>
                <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-100 aspect-[4/3] flex items-center justify-center">
                  {previewUrl ? (
                    <img
                      src={previewUrl}
                      alt={record.original_filename}
                      className="w-full h-full object-contain"
                    />
                  ) : (
                    <Loader2 className="w-6 h-6 text-slate-400 animate-spin" />
                  )}
                </div>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  onClick={() => setFullSizeOpen(true)}
                  disabled={!previewUrl}
                  className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs font-medium text-slate-700 transition cursor-pointer"
                >
                  <Eye className="w-3.5 h-3.5" />
                  <span>View Full Size</span>
                </button>
                <button
                  type="button"
                  onClick={handleRemove}
                  className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl border border-red-200 hover:bg-red-50 text-xs font-medium text-red-600 transition cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Remove</span>
                </button>
              </div>
            </div>

            {/* File Metadata Card */}
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                  <FileText className="w-4 h-4 text-teal-600" />
                  <span>File Metadata</span>
                </div>
                <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                  Programmatic
                </span>
              </div>

              <dl className="divide-y divide-slate-100 text-xs">
                {[
                  ["File name", meta.filename],
                  ["Format", meta.format],
                  ["File size", meta.file_size_formatted],
                  ["Dimensions", meta.dimensions],
                  ["Capture date", meta.capture_date],
                  ["GPS data", meta.gps_info],
                  ["Editing software", meta.editing_software],
                  ["Camera model", meta.camera_model],
                ].map(([label, val]) => (
                  <div key={label} className="py-2 flex items-start justify-between gap-3">
                    <dt className="font-semibold text-slate-600 shrink-0">{label}</dt>
                    <dd className="text-slate-800 text-right break-all">
                      {val || "Not Available"}
                    </dd>
                  </div>
                ))}
              </dl>

              {exifEntries.length > 0 && (
                <details className="mt-3 pt-2 border-t border-slate-100">
                  <summary className="text-xs font-semibold text-teal-700 cursor-pointer">
                    View Extracted EXIF Tags ({exifEntries.length})
                  </summary>
                  <div className="mt-2 max-h-36 overflow-y-auto bg-slate-50 rounded-lg p-2.5 space-y-1 text-[11px]">
                    {exifEntries.map(([k, v]) => (
                      <div key={k} className="flex justify-between gap-2">
                        <span className="font-medium text-slate-600">{k}:</span>
                        <span className="text-slate-800 text-right break-all">{String(v)}</span>
                      </div>
                    ))}
                  </div>
                </details>
              )}
            </div>

            {/* AI Screening Summary Card */}
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center gap-2 text-sm font-bold text-slate-900 mb-3">
                  <Sparkles className="w-4 h-4 text-teal-600" />
                  <span>AI Screening</span>
                </div>

                <div
                  className={`rounded-xl px-3.5 py-2 text-xs font-medium flex items-center justify-center gap-2 mb-3 ${
                    screening
                      ? "bg-emerald-50 text-emerald-700"
                      : "bg-sky-50 text-sky-700"
                  }`}
                >
                  {screening ? (
                    <>
                      <CheckCircle2 className="w-4 h-4" />
                      <span>Screening completed</span>
                    </>
                  ) : (
                    <>
                      <Info className="w-4 h-4" />
                      <span>Ready for analysis</span>
                    </>
                  )}
                </div>

                <button
                  type="button"
                  onClick={handleStartAnalysis}
                  disabled={analyzing}
                  className="w-full py-2.5 px-4 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-sm font-semibold flex items-center justify-center gap-2 transition cursor-pointer mb-4"
                >
                  {analyzing ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Play className="w-4 h-4" />
                  )}
                  <span>
                    {analyzing
                      ? "Running Gemini Screening..."
                      : screening
                      ? "Re-run Analysis"
                      : "Start Analysis"}
                  </span>
                </button>

                <div className="space-y-2 text-xs">
                  <div className="flex items-center justify-between gap-2 bg-slate-50 rounded-lg px-3 py-2">
                    <span className="font-medium text-slate-700">AI-generated indicators</span>
                    <span className="text-slate-600 truncate max-w-[140px]">
                      {screening ? "Screened" : "—"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between gap-2 bg-slate-50 rounded-lg px-3 py-2">
                    <span className="font-medium text-slate-700">Manipulation indicators</span>
                    <span className="text-slate-600 truncate max-w-[140px]">
                      {screening ? "Screened" : "—"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between gap-2 bg-slate-50 rounded-lg px-3 py-2">
                    <span className="font-medium text-slate-700">Visual inconsistencies</span>
                    <span className="text-slate-600 truncate max-w-[140px]">
                      {screening ? "Screened" : "—"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between gap-2 bg-slate-50 rounded-lg px-3 py-2">
                    <span className="font-medium text-slate-700">Overall assessment</span>
                    <AssessmentBadge label={screening?.final_assessment} />
                  </div>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={handleGenerateReport}
                  disabled={!screening || generatingReport}
                  className="w-full py-2.5 px-4 rounded-xl bg-[#0F2136] hover:bg-[#17304d] disabled:opacity-45 text-white text-sm font-semibold flex items-center justify-center gap-2 transition cursor-pointer"
                >
                  {generatingReport ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <FileCheck className="w-4 h-4" />
                  )}
                  <span>
                    {generatingReport ? "Generating PDF..." : "Generate & View Report"}
                  </span>
                  {!generatingReport && <ArrowRight className="w-4 h-4" />}
                </button>
                <p className="text-[11px] text-slate-400 text-center mt-1.5">
                  Opens Reports section to preview and download the PDF.
                </p>
              </div>
            </div>
          </div>

          {/* Full Structured Gemini Screening Results */}
          {screening && (
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                <div className="flex items-center gap-2">
                  <Cpu className="w-5 h-5 text-teal-600" />
                  <h2 className="text-lg font-bold text-slate-900">
                    Detailed Gemini AI Screening Observations
                  </h2>
                </div>
                <AssessmentBadge label={screening.final_assessment} />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-sm">
                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">1. Image Overview</h3>
                  <p className="text-slate-600 leading-relaxed">{screening.image_overview}</p>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">2. AI Screening Findings</h3>
                  <div className="space-y-1.5 text-xs text-slate-600 bg-slate-50 rounded-xl p-3.5">
                    <p>
                      <strong className="text-slate-800">AI-Generated Traits:</strong>{" "}
                      {screening.ai_generated_indicators}
                    </p>
                    <p>
                      <strong className="text-slate-800">Manipulation / Editing:</strong>{" "}
                      {screening.manipulation_indicators}
                    </p>
                    <p>
                      <strong className="text-slate-800">Lighting &amp; Consistency:</strong>{" "}
                      {screening.visual_inconsistencies}
                    </p>
                  </div>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(screening.ai_screening_findings || []).map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">3. Suspicious Indicators</h3>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(screening.suspicious_indicators || []).map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">4. Supporting Explanation</h3>
                  <p className="text-slate-600 leading-relaxed">
                    {screening.supporting_explanation}
                  </p>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">5. Final Assessment</h3>
                  <div>
                    <AssessmentBadge label={screening.final_assessment} />
                  </div>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">6. Limitations</h3>
                  <p className="text-slate-600 leading-relaxed">{screening.limitations}</p>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {/* Disclaimer Footer */}
      <div className="bg-sky-50/80 border border-sky-200 rounded-xl px-4 py-3 flex items-center gap-2.5 text-xs text-slate-700">
        <Info className="w-4 h-4 text-sky-600 shrink-0" />
        <span>
          AI screening provides preliminary observations, not proof of authenticity or manipulation.
        </span>
      </div>

      {/* Full Size Modal */}
      <Modal
        open={fullSizeOpen}
        onClose={() => setFullSizeOpen(false)}
        title={record?.original_filename || "Image Preview"}
      >
        {previewUrl && (
          <img
            src={previewUrl}
            alt={record?.original_filename || "Uploaded preview"}
            className="max-h-[75vh] mx-auto rounded-lg object-contain"
          />
        )}
      </Modal>
    </div>
  );
}
