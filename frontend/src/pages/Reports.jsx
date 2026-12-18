import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Calendar,
  CheckCircle2,
  Download,
  Eye,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  Layers,
  Loader2,
  Search,
} from "lucide-react";
import AlertBanner from "../components/common/AlertBanner";
import Modal from "../components/common/Modal";
import StatCard from "../components/dashboard/StatCard";
import { getErrorMessage } from "../services/api";
import { reportService } from "../services/reportService";

function formatFileSize(bytes) {
  if (!bytes && bytes !== 0) return "Not Available";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(iso) {
  if (!iso) return "Not Available";
  try {
    return new Date(iso).toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

export default function Reports() {
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedReportId = searchParams.get("selected");

  const [stats, setStats] = useState({
    total_reports: 0,
    image_analysis_reports: 0,
    document_analysis_reports: 0,
    image_investigation_reports: 0,
  });
  const [reports, setReports] = useState([]);
  const [selectedReport, setSelectedReport] = useState(null);
  const [pdfPreviewUrl, setPdfPreviewUrl] = useState("");
  const [sourcePreviewUrl, setSourcePreviewUrl] = useState("");
  const [previewLoading, setPreviewLoading] = useState(false);

  const [search, setSearch] = useState("");
  const [analysisType, setAnalysisType] = useState("all");
  const [dateRange, setDateRange] = useState("all");

  const [loadingList, setLoadingList] = useState(true);
  const [downloadingId, setDownloadingId] = useState("");
  const [error, setError] = useState("");
  const [fullPreviewOpen, setFullPreviewOpen] = useState(false);

  const loadPreviewForReport = useCallback(async (report) => {
    if (!report) return;
    setSelectedReport(report);
    setPreviewLoading(true);
    setPdfPreviewUrl((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return "";
    });
    setSourcePreviewUrl((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return "";
    });

    try {
      const pdfUrl = await reportService.fetchPreviewPdfUrl(report.report_id);
      setPdfPreviewUrl(pdfUrl);
      if (report.source_category === "images") {
        try {
          const imgUrl = await reportService.fetchSourcePreviewUrl(report.report_id);
          setSourcePreviewUrl(imgUrl);
        } catch {
          // Optional source thumbnail
        }
      }
    } catch (err) {
      setError(getErrorMessage(err, "Failed to load PDF preview."));
    } finally {
      setPreviewLoading(false);
    }
  }, []);

  const fetchReportsAndStats = useCallback(async () => {
    setLoadingList(true);
    setError("");
    try {
      const [statsRes, listRes] = await Promise.all([
        reportService.getStats(),
        reportService.listReports({
          search: search.trim(),
          analysisType,
          dateRange,
        }),
      ]);
      setStats(statsRes);
      const list = listRes.reports || [];
      setReports(list);

      if (list.length > 0) {
        const match = requestedReportId
          ? list.find((r) => r.report_id === requestedReportId || r.id === requestedReportId)
          : null;
        const target = match || list[0];
        if (!selectedReport || (match && selectedReport.report_id !== match.report_id) || !list.some((r) => r.report_id === selectedReport.report_id)) {
          await loadPreviewForReport(target);
        }
      } else {
        setSelectedReport(null);
      }
    } catch (err) {
      setError(getErrorMessage(err, "Failed to load reports."));
    } finally {
      setLoadingList(false);
    }
  }, [search, analysisType, dateRange]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    fetchReportsAndStats();
  }, [fetchReportsAndStats]);

  useEffect(() => {
    return () => {
      if (pdfPreviewUrl) URL.revokeObjectURL(pdfPreviewUrl);
      if (sourcePreviewUrl) URL.revokeObjectURL(sourcePreviewUrl);
    };
  }, [pdfPreviewUrl, sourcePreviewUrl]);

  const handleSelectReport = (report) => {
    setSearchParams({ selected: report.report_id });
    loadPreviewForReport(report);
  };

  const handleDownload = async (report) => {
    setError("");
    setDownloadingId(report.report_id);
    try {
      await reportService.downloadReportPdf(report.report_id, `${report.report_id}.pdf`);
    } catch (err) {
      setError(getErrorMessage(err, "Failed to download PDF report."));
    } finally {
      setDownloadingId("");
    }
  };

  const typeBadge = (type, label) => {
    if (type === "image_analysis") {
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium bg-teal-50 text-teal-700 border border-teal-200/70">
          <ImageIcon className="w-3.5 h-3.5" />
          {label}
        </span>
      );
    }
    if (type === "document_analysis") {
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium bg-sky-50 text-sky-700 border border-sky-200/70">
          <FileText className="w-3.5 h-3.5" />
          {label}
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200/70">
        <Search className="w-3.5 h-3.5" />
        {label}
      </span>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-teal-600 text-white flex items-center justify-center shadow-xs">
          <FileSpreadsheet className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Reports</h1>
          <p className="text-sm text-slate-500">
            View, preview, and download your generated forensic screening PDF reports.
          </p>
        </div>
      </div>

      <AlertBanner type="error" message={error} onDismiss={() => setError("")} />

      {/* Dynamic Report Statistics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Reports"
          value={stats.total_reports}
          icon={Layers}
          accent="teal"
        />
        <StatCard
          title="Image Analysis Reports"
          value={stats.image_analysis_reports}
          icon={ImageIcon}
          accent="sky"
        />
        <StatCard
          title="Document Analysis Reports"
          value={stats.document_analysis_reports}
          icon={FileText}
          accent="indigo"
        />
        <StatCard
          title="Image Investigation Reports"
          value={stats.image_investigation_reports}
          icon={Search}
          accent="rose"
        />
      </div>

      {/* Reports Table + Search & Filters */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
        <div className="p-5 border-b border-slate-200 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
          <h2 className="text-base font-bold text-slate-900">Generated Reports</h2>

          <div className="flex flex-wrap items-center gap-3">
            <div className="relative flex-1 sm:w-64">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by report ID, name, or file..."
                className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-teal-500"
              />
            </div>

            <select
              value={analysisType}
              onChange={(e) => setAnalysisType(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-200 text-xs font-medium text-slate-700 bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
              aria-label="Filter by report type"
            >
              <option value="all">All Report Types</option>
              <option value="image_analysis">Image Analysis</option>
              <option value="document_analysis">Document Analysis</option>
              <option value="image_investigation">Image Investigation</option>
            </select>

            <div className="flex items-center border border-slate-200 rounded-xl px-2.5 py-2 bg-white">
              <Calendar className="w-3.5 h-3.5 text-slate-400 mr-1.5" />
              <select
                value={dateRange}
                onChange={(e) => setDateRange(e.target.value)}
                className="text-xs font-medium text-slate-700 bg-transparent focus:outline-none"
                aria-label="Filter by date"
              >
                <option value="all">All Dates</option>
                <option value="today">Today</option>
                <option value="7d">Last 7 Days</option>
                <option value="30d">Last 30 Days</option>
              </select>
            </div>
          </div>
        </div>

        {loadingList ? (
          <div className="p-10 flex items-center justify-center text-sm text-slate-500">
            <Loader2 className="w-5 h-5 text-teal-600 animate-spin mr-2" />
            <span>Loading reports...</span>
          </div>
        ) : reports.length === 0 ? (
          <div className="p-12 text-center">
            <FileSpreadsheet className="w-10 h-10 text-slate-300 mx-auto mb-2" />
            <p className="text-sm font-semibold text-slate-700">No reports found</p>
            <p className="text-xs text-slate-400 mt-1">
              Run an Image Analysis, Document Analysis, or Image Investigation and click Generate Report to create a PDF.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                  <th className="py-3 px-4">Report ID</th>
                  <th className="py-3 px-4">Report Name</th>
                  <th className="py-3 px-4">Analysis Type</th>
                  <th className="py-3 px-4">Source Filename</th>
                  <th className="py-3 px-4">Generated Date</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reports.map((rep) => {
                  const isSelected = selectedReport?.report_id === rep.report_id;
                  return (
                    <tr
                      key={rep.report_id}
                      className={`transition ${
                        isSelected ? "bg-teal-50/60" : "hover:bg-slate-50"
                      }`}
                    >
                      <td className="py-3 px-4 font-mono font-semibold text-slate-800 whitespace-nowrap">
                        {rep.report_id}
                      </td>
                      <td className="py-3 px-4 font-medium text-slate-900">
                        {rep.report_name}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        {typeBadge(rep.analysis_type, rep.analysis_type_label)}
                      </td>
                      <td className="py-3 px-4 text-slate-600 max-w-[180px] truncate">
                        {rep.source_filename}
                      </td>
                      <td className="py-3 px-4 text-slate-600 whitespace-nowrap">
                        {formatDate(rep.generated_at)}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 text-emerald-800">
                          <CheckCircle2 className="w-3 h-3" />
                          {rep.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap text-right">
                        <div className="inline-flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => handleSelectReport(rep)}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 font-medium cursor-pointer"
                          >
                            <Eye className="w-3.5 h-3.5" />
                            <span>Preview</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDownload(rep)}
                            disabled={downloadingId === rep.report_id}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white font-medium cursor-pointer"
                          >
                            {downloadingId === rep.report_id ? (
                              <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            ) : (
                              <Download className="w-3.5 h-3.5" />
                            )}
                            <span>Download</span>
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Report Preview + Report Details */}
      {selectedReport && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <Eye className="w-4 h-4 text-teal-600" />
                <span>Report Preview</span>
              </div>
              <button
                type="button"
                onClick={() => setFullPreviewOpen(true)}
                disabled={!pdfPreviewUrl}
                className="text-xs font-medium text-teal-700 hover:underline cursor-pointer"
              >
                Expand Preview
              </button>
            </div>

            {previewLoading ? (
              <div className="h-[440px] rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-center">
                <Loader2 className="w-6 h-6 text-teal-600 animate-spin mr-2" />
                <span className="text-xs text-slate-600">Loading PDF preview...</span>
              </div>
            ) : pdfPreviewUrl ? (
              <iframe
                src={pdfPreviewUrl}
                title={`Preview ${selectedReport.report_id}`}
                className="w-full h-[440px] rounded-xl border border-slate-200 bg-slate-100"
              />
            ) : (
              <div className="h-[440px] rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-center text-xs text-slate-500">
                PDF preview unavailable.
              </div>
            )}
          </div>

          <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2 text-sm font-bold text-slate-900 mb-4">
                <FileText className="w-4 h-4 text-teal-600" />
                <span>Report Details</span>
              </div>

              <div className="flex flex-col sm:flex-row gap-4">
                <dl className="flex-1 divide-y divide-slate-100 text-xs">
                  {[
                    ["Report ID", selectedReport.report_id],
                    ["Report Name", selectedReport.report_name],
                    ["Analysis Type", selectedReport.analysis_type_label],
                    [
                      "Source File",
                      `${selectedReport.source_filename} (${formatFileSize(
                        selectedReport.source_file_size
                      )})`,
                    ],
                    ["Generated Date", formatDate(selectedReport.generated_at)],
                    ["Total Pages", selectedReport.total_pages],
                    ["Assessment", selectedReport.assessment],
                    ["Status", selectedReport.status],
                  ].map(([k, v]) => (
                    <div key={k} className="py-2 flex items-start justify-between gap-3">
                      <dt className="font-semibold text-slate-600 shrink-0">{k}</dt>
                      <dd className="text-slate-900 text-right break-all">{String(v)}</dd>
                    </div>
                  ))}
                </dl>

                {sourcePreviewUrl && (
                  <div className="w-full sm:w-32 shrink-0">
                    <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-100 aspect-square">
                      <img
                        src={sourcePreviewUrl}
                        alt={selectedReport.source_filename}
                        className="w-full h-full object-cover"
                      />
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="mt-5 pt-4 border-t border-slate-100 space-y-2.5">
              <button
                type="button"
                onClick={() => handleDownload(selectedReport)}
                disabled={downloadingId === selectedReport.report_id}
                className="w-full py-2.5 px-4 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold flex items-center justify-center gap-2 transition cursor-pointer"
              >
                <Download className="w-4 h-4" />
                <span>Download PDF</span>
              </button>
              <button
                type="button"
                onClick={() => setFullPreviewOpen(true)}
                disabled={!pdfPreviewUrl}
                className="w-full py-2.5 px-4 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-700 text-sm font-medium flex items-center justify-center gap-2 transition cursor-pointer"
              >
                <Eye className="w-4 h-4" />
                <span>Preview Full Report</span>
              </button>
            </div>
          </div>
        </div>
      )}

      <Modal
        open={fullPreviewOpen}
        onClose={() => setFullPreviewOpen(false)}
        title={selectedReport ? `${selectedReport.report_id} — ${selectedReport.report_name}` : "PDF Report"}
        maxWidth="max-w-5xl"
      >
        {pdfPreviewUrl && (
          <iframe
            src={pdfPreviewUrl}
            title="Full PDF Preview"
            className="w-full h-[78vh] rounded-lg border border-slate-200"
          />
        )}
      </Modal>
    </div>
  );
}
