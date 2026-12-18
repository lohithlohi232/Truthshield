import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Binoculars,
  Box,
  ClipboardList,
  Compass,
  Eye,
  FileCheck,
  FileText,
  Image as ImageIcon,
  Info,
  Loader2,
  MapPin,
  Play,
  Search,
  Share2,
  Sparkles,
  Target,
  Trash2,
  Upload,
  Users,
} from "lucide-react";
import AlertBanner from "../components/common/AlertBanner";
import AssessmentBadge from "../components/common/AssessmentBadge";
import Modal from "../components/common/Modal";
import WorkflowCard from "../components/common/WorkflowCard";
import DropzoneUpload from "../components/upload/DropzoneUpload";
import { analysisService } from "../services/analysisService";
import { getErrorMessage } from "../services/api";

export default function ImageInvestigation() {
  const navigate = useNavigate();

  const [record, setRecord] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [investigating, setInvestigating] = useState(false);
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
      const uploaded = await analysisService.uploadImageInvestigation(file);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      const blobUrl = await analysisService.fetchImageInvestigationFileUrl(uploaded.id);
      setPreviewUrl(blobUrl);
      setRecord(uploaded);
      setSuccessMsg("Suspicious image uploaded. Ready to examine the scene.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to upload investigation image."));
    } finally {
      setUploading(false);
    }
  };

  const handleStartInvestigation = async () => {
    if (!record) return;
    setError("");
    setSuccessMsg("");
    setInvestigating(true);
    try {
      const updated = await analysisService.runImageInvestigation(record.id);
      setRecord(updated);
      setSuccessMsg("AI-assisted scene examination completed.");
    } catch (err) {
      setError(getErrorMessage(err, "Gemini AI image investigation failed."));
    } finally {
      setInvestigating(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!record) return;
    setError("");
    setGeneratingReport(true);
    try {
      const report = await analysisService.generateImageInvestigationReport(record.id);
      navigate(`/reports?selected=${encodeURIComponent(report.report_id)}`);
    } catch (err) {
      setError(getErrorMessage(err, "Failed to generate investigation report."));
      setGeneratingReport(false);
    }
  };

  const handleRemove = async () => {
    if (!record) return;
    setError("");
    setSuccessMsg("");
    try {
      await analysisService.deleteImageInvestigation(record.id);
    } catch {
      // Ignore if already removed
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl("");
    setRecord(null);
  };

  const inv = record?.investigation_result || null;

  const workflowSteps = [
    { label: "Upload Image", icon: Upload, done: Boolean(record), active: !record },
    { label: "Examine Scene", icon: Search, done: Boolean(inv), active: Boolean(record) && !inv },
    { label: "Gemini AI Investigation", icon: Sparkles, done: Boolean(inv), active: false },
    {
      label: "Generate PDF Report",
      icon: FileCheck,
      done: Boolean(record?.report_id),
      active: Boolean(inv) && !record?.report_id,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-teal-600 text-white flex items-center justify-center shadow-xs">
          <Search className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Image Investigation</h1>
          <p className="text-sm text-slate-500">
            Examine scene details, visible evidence, and identify preliminary investigative leads.
          </p>
        </div>
      </div>

      <AlertBanner type="error" message={error} onDismiss={() => setError("")} />
      <AlertBanner type="success" message={successMsg} onDismiss={() => setSuccessMsg("")} />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6">
          <DropzoneUpload
            title="Upload a suspicious image"
            subtitle="JPG, JPEG, PNG, WEBP • Max 10 MB"
            buttonLabel="Choose Image"
            accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
            uploading={uploading}
            onFileSelected={handleUpload}
          />
        </div>
        <div className="lg:col-span-6">
          <WorkflowCard title="Investigation Workflow" steps={workflowSteps} />
        </div>
      </div>

      {!record ? (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-10 text-center text-slate-500">
          <Search className="w-10 h-10 text-slate-300 mx-auto mb-2" />
          <p className="text-sm font-medium text-slate-700">No investigation image uploaded</p>
          <p className="text-xs text-slate-400 mt-1">
            Upload a suspicious image to generate structured scene observations and investigative leads.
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
                <div className="mt-3 text-xs text-slate-500 flex justify-between">
                  <span className="truncate font-medium text-slate-700">
                    {record.original_filename}
                  </span>
                  <span className="shrink-0 ml-2">
                    {record.metadata?.dimensions}
                  </span>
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

            {/* Scene Observations Card */}
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                    <ClipboardList className="w-4 h-4 text-teal-600" />
                    <span>Scene Observations</span>
                  </div>
                  <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                    Visible Only
                  </span>
                </div>

                <button
                  type="button"
                  onClick={handleStartInvestigation}
                  disabled={investigating}
                  className="w-full py-2.5 px-4 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-sm font-semibold flex items-center justify-center gap-2 transition cursor-pointer mb-4"
                >
                  {investigating ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Play className="w-4 h-4" />
                  )}
                  <span>
                    {investigating
                      ? "Examining Scene..."
                      : inv
                      ? "Re-examine Scene"
                      : "Start Investigation"}
                  </span>
                </button>

                <div className="space-y-2.5 text-xs">
                  <div className="bg-slate-50 rounded-xl p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-slate-800 mb-1">
                      <MapPin className="w-3.5 h-3.5 text-teal-600" />
                      <span>Environment &amp; Surroundings</span>
                    </div>
                    <p className="text-slate-600 leading-relaxed">
                      {inv ? inv.environment_and_surroundings : "Run investigation to inspect surroundings."}
                    </p>
                  </div>

                  <div className="bg-slate-50 rounded-xl p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-slate-800 mb-1">
                      <Box className="w-3.5 h-3.5 text-teal-600" />
                      <span>Visible Objects</span>
                    </div>
                    <p className="text-slate-600 leading-relaxed">
                      {inv
                        ? (inv.visible_objects || []).slice(0, 4).join(", ")
                        : "Pending scene examination."}
                    </p>
                  </div>

                  <div className="bg-slate-50 rounded-xl p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-slate-800 mb-1">
                      <Users className="w-3.5 h-3.5 text-teal-600" />
                      <span>People (Visible Characteristics)</span>
                    </div>
                    <p className="text-slate-600 leading-relaxed">
                      {inv ? inv.people_visible_characteristics : "Pending scene examination."}
                    </p>
                  </div>

                  <div className="bg-slate-50 rounded-xl p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-slate-800 mb-1">
                      <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
                      <span>Unusual Elements</span>
                    </div>
                    <p className="text-slate-600 leading-relaxed">
                      {inv
                        ? (inv.unusual_or_suspicious_elements || []).join("; ")
                        : "Pending scene examination."}
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* Investigation Findings & Report Card */}
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                    <Target className="w-4 h-4 text-teal-600" />
                    <span>Investigation Findings</span>
                  </div>
                  <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-indigo-50 text-indigo-700">
                    AI-Assisted
                  </span>
                </div>

                <div className="space-y-2.5 text-xs">
                  <div className="bg-slate-50 rounded-xl p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-slate-800 mb-1">
                      <FileText className="w-3.5 h-3.5 text-indigo-600" />
                      <span>Relevant Visual Evidence</span>
                    </div>
                    <p className="text-slate-600 leading-relaxed">
                      {inv
                        ? (inv.relevant_visual_evidence || []).join("; ")
                        : "Pending investigation."}
                    </p>
                  </div>

                  <div className="bg-slate-50 rounded-xl p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-slate-800 mb-1">
                      <Share2 className="w-3.5 h-3.5 text-indigo-600" />
                      <span>Relationships Between Elements</span>
                    </div>
                    <p className="text-slate-600 leading-relaxed">
                      {inv ? inv.relationships_between_elements : "Pending investigation."}
                    </p>
                  </div>

                  <div className="bg-slate-50 rounded-xl p-3">
                    <div className="flex items-center gap-1.5 font-semibold text-slate-800 mb-1">
                      <Binoculars className="w-3.5 h-3.5 text-indigo-600" />
                      <span>Possible Investigation Leads</span>
                    </div>
                    {inv ? (
                      <ul className="list-disc pl-4 text-slate-600 space-y-0.5">
                        {(inv.possible_investigation_leads || []).slice(0, 3).map((lead, idx) => (
                          <li key={idx}>{lead}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-slate-600">Pending investigation.</p>
                    )}
                  </div>

                  <div className="bg-teal-50/70 border border-teal-100 rounded-xl p-3">
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="font-semibold text-slate-800">Preliminary Summary</span>
                      {inv && <AssessmentBadge label={record.final_assessment} />}
                    </div>
                    <p className="text-slate-700 leading-relaxed">
                      {inv
                        ? inv.overall_assessment_summary
                        : "Start investigation to generate structured investigative leads."}
                    </p>
                  </div>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={handleGenerateReport}
                  disabled={!inv || generatingReport}
                  className="w-full py-2.5 px-4 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-45 text-white text-sm font-semibold flex items-center justify-center gap-2 transition cursor-pointer"
                >
                  {generatingReport ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <FileCheck className="w-4 h-4" />
                  )}
                  <span>
                    {generatingReport
                      ? "Generating PDF..."
                      : "Generate & View Investigation Report"}
                  </span>
                  {!generatingReport && <ArrowRight className="w-4 h-4" />}
                </button>
                <p className="text-[11px] text-slate-400 text-center mt-1.5">
                  Opens Reports section to preview and download the investigation PDF.
                </p>
              </div>
            </div>
          </div>

          {/* Complete 10-Section Investigation Detail Panel */}
          {inv && (
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                <div className="flex items-center gap-2">
                  <Compass className="w-5 h-5 text-teal-600" />
                  <h2 className="text-lg font-bold text-slate-900">
                    Structured Scene Investigation Documentation
                  </h2>
                </div>
                <span className="text-xs text-slate-500">
                  Distinguishes visible facts from AI-assisted leads
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-sm">
                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">1. Scene Description</h3>
                  <p className="text-slate-600 leading-relaxed">{inv.scene_description}</p>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">2. Environment and Surroundings</h3>
                  <p className="text-slate-600 leading-relaxed">{inv.environment_and_surroundings}</p>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">3. Visible Objects</h3>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(inv.visible_objects || []).map((obj, idx) => (
                      <li key={idx}>{obj}</li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">4. People and Visible Characteristics</h3>
                  <p className="text-slate-600 leading-relaxed">{inv.people_visible_characteristics}</p>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">5. Relevant Visual Evidence</h3>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(inv.relevant_visual_evidence || []).map((ev, idx) => (
                      <li key={idx}>{ev}</li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">6. Relationships Between Visible Elements</h3>
                  <p className="text-slate-600 leading-relaxed">{inv.relationships_between_elements}</p>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">7. Unusual or Suspicious Elements</h3>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(inv.unusual_or_suspicious_elements || []).map((el, idx) => (
                      <li key={idx}>{el}</li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">8. Possible Investigation Leads (AI Interpretations)</h3>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(inv.possible_investigation_leads || []).map((lead, idx) => (
                      <li key={idx}>{lead}</li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">9. Further Examination Recommendations</h3>
                  <ul className="list-disc pl-5 text-slate-600 space-y-1">
                    {(inv.further_examination_recommendations || []).map((rec, idx) => (
                      <li key={idx}>{rec}</li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="font-semibold text-slate-900 mb-1">10. Investigation Limitations</h3>
                  <p className="text-slate-600 leading-relaxed">{inv.investigation_limitations}</p>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      <div className="bg-sky-50/80 border border-sky-200 rounded-xl px-4 py-3 flex items-center gap-2.5 text-xs text-slate-700">
        <Info className="w-4 h-4 text-sky-600 shrink-0" />
        <span>
          AI-generated observations are preliminary investigative leads based on visible characteristics, not verified facts or forensic proof.
        </span>
      </div>

      <Modal
        open={fullSizeOpen}
        onClose={() => setFullSizeOpen(false)}
        title={record?.original_filename || "Investigation Image"}
      >
        {previewUrl && (
          <img
            src={previewUrl}
            alt={record?.original_filename || "Suspicious image"}
            className="max-h-[75vh] mx-auto rounded-lg object-contain"
          />
        )}
      </Modal>
    </div>
  );
}
