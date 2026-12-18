import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  Cpu,
  Eye,
  FileCheck,
  FileText,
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

export default function DocumentAnalysis() {
  const navigate = useNavigate();

  const [record, setRecord] = useState(null);
  const [docBlobUrl, setDocBlobUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [fullSizeOpen, setFullSizeOpen] = useState(false);

  useEffect(() => {
    return () => {
      if (docBlobUrl) URL.revokeObjectURL(docBlobUrl);
    };
  }, [docBlobUrl]);

  const handleUpload = async (file) => {
    setError("");
    setSuccessMsg("");
    setUploading(true);
    try {
      const uploaded = await analysisService.uploadDocumentAnalysis(file);
      if (docBlobUrl) URL.revokeObjectURL(docBlobUrl);

      if (uploaded.file_format === "PDF") {
        const blobUrl = await analysisService.fetchDocumentAnalysisFileUrl(uploaded.id);
        setDocBlobUrl(blobUrl);
      } else {
        setDocBlobUrl("");
      }

      setRecord(uploaded);
      setSuccessMsg("Document uploaded and metadata extracted successfully.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to upload document."));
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
      const updated = await analysisService.runDocumentAnalysis(record.id);
      setRecord(updated);
      setSuccessMsg("Preliminary Gemini AI document screening completed.");
    } catch (err) {
      setError(getErrorMessage(err, "Gemini AI document screening failed."));
    } finally {
      setAnalyzing(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!record) return;
    setError("");
    setGeneratingReport(true);
    try {
      const report = await analysisService.generateDocumentAnalysisReport(record.id);
      navigate(`/reports?selected=${encodeURIComponent(report.report_id)}`);
    } catch (err) {
      setError(getErrorMessage(err, "Failed to generate document report."));
      setGeneratingReport(false);
    }
  };

  const handleRemove = async () => {
    if (!record) return;
    setError("");
    setSuccessMsg("");
    try {
      await analysisService.deleteDocumentAnalysis(record.id);
    } catch {
      // Ignore if already removed
    }
    if (docBlobUrl) URL.revokeObjectURL(docBlobUrl);
    setDocBlobUrl("");
    setRecord(null);
  };

  const meta = record?.metadata || {};
  const screening = record?.screening_result || null;
  const extraProps = Object.entries(meta.additional_properties || {});

  const workflowSteps = [
    { label: "Upload Document", icon: Upload, done: Boolean(record), active: !record },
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

  const renderDocumentPreview = (tall = false) => {
    if (!record) return null;
    if (record.file_format === "PDF" && docBlobUrl) {
      return (
        <iframe
          src={docBlobUrl}
          title={record.original_filename}
          className={`w-full rounded-xl border border-slate-200 bg-slate-100 ${
            tall ? "h-[75vh]" : "h-64"
          }`}
        />
      );
    }
    return (
      <div
        className={`w-full rounded-xl border border-slate-200 bg-slate-50 p-4 overflow-y-auto text-xs text-slate-700 whitespace-pre-wrap leading-relaxed font-mono ${
          tall ? "h-[70vh]" : "h-64"
        }`}
      >
        {record.preview_text || "No extractable plain text preview available."}
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-teal-600 text-white flex items-center justify-center shadow-xs">
          <FileText className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Document Analysis</h1>
          <p className="text-sm text-slate-500">
            Screen uploaded PDF, DOC, and DOCX documents for potential tampering indicators and inconsistencies.
          </p>
        </div>
      </div>

      <AlertBanner type="error" message={error} onDismiss={() => setError("")} />
      <AlertBanner type="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6">
          <DropzoneUpload
            title="Upload a document"
            subtitle="PDF, DOC, DOCX • Max 10 MB"
            buttonLabel="Choose Document"
            accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            uploading={uploading}
            onFileSelected={handleUpload}
            icon={FileText}
          />
        </div>
        <div className="lg:col-span-6">
          <WorkflowCard title="Analysis Workflow" steps={workflowSteps} />
        </div>
      </div>

      {!record ? (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-10 text-center text-slate-500">
          <FileText className="w-10 h-10 text-slate-300 mx-auto mb-2" />
          <p className="text-sm font-medium text-slate-700">No document uploaded yet</p>
          <p className="text-xs text-slate-400 mt-1">
            Select a PDF, DOC, or DOCX file above to inspect document properties and run AI screening.
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Uploaded Document Preview Card */}
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                    <FileText className="w-4 h-4 text-teal-600" />
                    <span>Uploaded Document</span>
                  </div>
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                    {record.file_format}
                  </span>
                </div>
                {renderDocumentPreview(false)}
              </div>

              <div className="mt-4 grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  onClick={() => setFullSizeOpen(true)}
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
                  ["Page count", meta.page_count],
                  ["Document title", meta.title],
                  ["Author", meta.author],
                  ["Created date", meta.creation_date],
                  ["Modified date", meta.modification_date],
                  ["Software", meta.software],
                ].map(([label, val]) => (
                  <div key={label} className="py-2 flex items-start justify-between gap-3">
                    <dt className="font-semibold text-slate-600 shrink-0">{label}</dt>
                    <dd className="text-slate-800 text-right break-all">
                      {val !== undefined && val !== null && val !== "" ? String(val) : "Not Available"}
                    </dd>
                  </div>
                ))}
              </dl>

              {extraProps.length > 0 && (
                <div className="mt-3 pt-2 border-t border-slate-100 space-y-1 text-[11px]">
                  {extraProps.map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-2">
                      <span className="font-medium text-slate-500">{k}:</span>
                      <span className="text-slate-700 text-right break-all">{String(v)}</span>
                    </div>
                  ))}
                </div>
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
                    <span className="font-medium text-slate-700">Possible tampering indicators</span>
                    <span className="text-slate-600">{screening ? "Screened" : "—"}</span>
                  </div>
                  <div className="flex items-center justify-between gap-2 bg-slate-50 rounded-lg px-3 py-2">
                    <span className="font-medium text-slate-700">Text &amp; formatting checks</span>
                    <span className="text-slate-600">{screening ? "Screened" : "—"}</span>
                  </div>
                  <div className="flex items-center justify-between gap-2 bg-slate-50 rounded-lg px-3 py-2">
                    <span className="font-medium text-slate-700">Metadata inconsistencies</span>
                    <span className="text-slate-600">{screening ? "Screened" : "—"}</span>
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
                  Opens Reports section to preview and download the generated PDF.
                </p>
              </div>
            </div>
          </div>

          {/* Full Structured Gemini Document Screening Results */}
          {screening && (
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                <div className="flex items-center gap-2">
                  <Cpu className="w-5 h-5 text-teal-600" />
                  <h2 className="text-lg font-bold text-slate-900">
                    Detailed Document Screening Report Preview
                  </h2>
                </div>
                <AssessmentBadge label={screening.final_assessment} />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-sm">
                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">1. Document Overview</h3>
                  <p className="text-slate-600 leading-relaxed">{screening.document_overview}</p>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">2. Extracted Metadata Summary</h3>
                  <div className="bg-slate-50 rounded-xl p-3.5 text-xs text-slate-700 space-y-1">
                    <div><strong>Title:</strong> {meta.title}</div>
                    <div><strong>Author:</strong> {meta.author}</div>
                    <div><strong>Created:</strong> {meta.creation_date} | <strong>Modified:</strong> {meta.modification_date}</div>
                    <div><strong>Software:</strong> {meta.software}</div>
                  </div>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">3. AI Screening Findings</h3>
                  <div className="space-y-1.5 text-xs text-slate-600 bg-slate-50 rounded-xl p-3.5">
                    <p>
                      <strong className="text-slate-800">Tampering Indicators:</strong>{" "}
                      {screening.possible_tampering_indicators}
                    </p>
                    <p>
                      <strong className="text-slate-800">Text &amp; Formatting:</strong>{" "}
                      {screening.text_formatting_inconsistencies}
                    </p>
                    <p>
                      <strong className="text-slate-800">Metadata Discrepancies:</strong>{" "}
                      {screening.metadata_inconsistencies}
                    </p>
                  </div>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(screening.ai_screening_findings || []).map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">4. Suspicious Indicators</h3>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(screening.suspicious_indicators || []).map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">5. Supporting Explanation</h3>
                  <p className="text-slate-600 leading-relaxed">
                    {screening.supporting_explanation}
                  </p>
                </div>

                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">6. Final Assessment &amp; 7. Limitations</h3>
                  <div className="mb-2">
                    <AssessmentBadge label={screening.final_assessment} />
                  </div>
                  <p className="text-slate-600 leading-relaxed">{screening.limitations}</p>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      <div className="bg-sky-50/80 border border-sky-200 rounded-xl px-4 py-3 flex items-center gap-2.5 text-xs text-slate-700">
        <Info className="w-4 h-4 text-sky-600 shrink-0" />
        <span>
          AI screening provides preliminary observations, not proof of document tampering or authenticity.
        </span>
      </div>

      <Modal
        open={fullSizeOpen}
        onClose={() => setFullSizeOpen(false)}
        title={record?.original_filename || "Document Preview"}
        maxWidth="max-w-5xl"
      >
        {renderDocumentPreview(true)}
      </Modal>
    </div>
  );
}
