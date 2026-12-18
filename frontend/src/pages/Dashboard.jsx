import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Calendar,
  Cpu,
  Database,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  Layers,
  Loader2,
  Search,
  Server,
  User as UserIcon,
  Zap,
} from "lucide-react";
import AlertBanner from "../components/common/AlertBanner";
import AnalysisChart from "../components/dashboard/AnalysisChart";
import StatCard from "../components/dashboard/StatCard";
import { useAuth } from "../context/AuthContext";
import { analysisService } from "../services/analysisService";
import { getErrorMessage } from "../services/api";

const PERIOD_OPTIONS = [
  { value: "all", label: "All Time" },
  { value: "30d", label: "Last 30 Days" },
  { value: "7d", label: "Last 7 Days" },
  { value: "90d", label: "Last 90 Days" },
];

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [period, setPeriod] = useState("all");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDashboard = useCallback(async (selectedPeriod) => {
    setLoading(true);
    setError("");
    try {
      const res = await analysisService.getDashboardStats(selectedPeriod);
      setData(res);
    } catch (err) {
      setError(getErrorMessage(err, "Failed to load dashboard statistics."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard(period);
  }, [period, fetchDashboard]);

  const stats = data?.stats || {};
  const sys = data?.system_status || {};

  const statusPill = (statusText) => {
    const ok = statusText === "Connected";
    return (
      <span
        className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-semibold ${
          ok
            ? "bg-emerald-100 text-emerald-800"
            : "bg-red-100 text-red-700"
        }`}
      >
        {statusText || "Unknown"}
      </span>
    );
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Welcome, {user?.full_name || "Investigator"}
          </h1>
          <p className="text-sm text-slate-500">
            TruthShield AI digital forensics screening overview
          </p>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          <div className="relative flex items-center bg-white border border-slate-200 rounded-xl px-3 py-2 shadow-2xs">
            <Calendar className="w-4 h-4 text-slate-500 mr-2" />
            <select
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
              className="text-sm font-medium text-slate-700 bg-transparent focus:outline-none cursor-pointer"
              aria-label="Filter dashboard period"
            >
              {PERIOD_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <Link
            to="/profile"
            className="flex items-center gap-2.5 bg-white border border-slate-200 rounded-xl px-3.5 py-2 shadow-2xs hover:bg-slate-50 transition"
          >
            <div className="w-6 h-6 rounded-full bg-teal-100 text-teal-700 flex items-center justify-center">
              <UserIcon className="w-3.5 h-3.5" />
            </div>
            <span className="text-sm font-medium text-slate-700">
              {user?.full_name || "Profile"}
            </span>
          </Link>
        </div>
      </div>

      <AlertBanner type="error" message={error} onDismiss={() => setError("")} />

      {loading && !data ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 flex items-center justify-center">
          <Loader2 className="w-6 h-6 text-teal-600 animate-spin mr-2" />
          <span className="text-sm text-slate-600">Loading real-time statistics...</span>
        </div>
      ) : (
        <>
          {/* Section A: Dashboard Statistics */}
          <section aria-label="Dashboard Statistics">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
              <StatCard
                title="Total Analyses"
                value={stats.total_analyses ?? 0}
                icon={Layers}
                accent="teal"
              />
              <StatCard
                title="Image Analyses"
                value={stats.image_analyses ?? 0}
                icon={ImageIcon}
                accent="sky"
              />
              <StatCard
                title="Document Analyses"
                value={stats.document_analyses ?? 0}
                icon={FileText}
                accent="indigo"
              />
              <StatCard
                title="Image Investigations"
                value={stats.image_investigations ?? 0}
                icon={Search}
                accent="rose"
              />
              <StatCard
                title="Reports Generated"
                value={stats.reports_generated ?? 0}
                icon={FileSpreadsheet}
                accent="emerald"
              />
              <StatCard
                title="Flagged Results"
                value={stats.flagged_results ?? 0}
                icon={AlertTriangle}
                accent="amber"
              />
            </div>
          </section>

          {/* Section B & C: Analysis Overview Chart + Quick Access */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7">
              <AnalysisChart data={data?.chart_data || []} />
            </div>

            <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <Zap className="w-5 h-5 text-teal-600" />
                  <h2 className="text-base font-bold text-slate-900">Quick Access</h2>
                </div>
                <p className="text-xs text-slate-500 mb-4">
                  Start a new preliminary forensic screening or investigation.
                </p>

                <div className="space-y-3">
                  <button
                    type="button"
                    onClick={() => navigate("/image-analysis")}
                    className="w-full flex items-center justify-between gap-3 p-3.5 rounded-xl border border-slate-200 hover:border-teal-300 hover:bg-teal-50/30 transition text-left cursor-pointer group"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-teal-50 text-teal-600 flex items-center justify-center shrink-0">
                        <ImageIcon className="w-5 h-5" />
                      </div>
                      <div>
                        <div className="text-sm font-semibold text-slate-900">
                          Upload Image
                        </div>
                        <div className="text-xs text-slate-500">
                          Analyze an image for possible manipulation or AI artifacts.
                        </div>
                      </div>
                    </div>
                    <div className="w-8 h-8 rounded-lg bg-teal-600 group-hover:bg-teal-700 text-white flex items-center justify-center shrink-0 transition">
                      <ArrowRight className="w-4 h-4" />
                    </div>
                  </button>

                  <button
                    type="button"
                    onClick={() => navigate("/document-analysis")}
                    className="w-full flex items-center justify-between gap-3 p-3.5 rounded-xl border border-slate-200 hover:border-sky-300 hover:bg-sky-50/30 transition text-left cursor-pointer group"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-sky-50 text-sky-600 flex items-center justify-center shrink-0">
                        <FileText className="w-5 h-5" />
                      </div>
                      <div>
                        <div className="text-sm font-semibold text-slate-900">
                          Upload Document
                        </div>
                        <div className="text-xs text-slate-500">
                          Screen a PDF, DOC, or DOCX for inconsistencies.
                        </div>
                      </div>
                    </div>
                    <div className="w-8 h-8 rounded-lg bg-teal-600 group-hover:bg-teal-700 text-white flex items-center justify-center shrink-0 transition">
                      <ArrowRight className="w-4 h-4" />
                    </div>
                  </button>

                  <button
                    type="button"
                    onClick={() => navigate("/image-investigation")}
                    className="w-full flex items-center justify-between gap-3 p-3.5 rounded-xl border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50/30 transition text-left cursor-pointer group"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center shrink-0">
                        <Search className="w-5 h-5" />
                      </div>
                      <div>
                        <div className="text-sm font-semibold text-slate-900">
                          Start Investigation
                        </div>
                        <div className="text-xs text-slate-500">
                          Examine an image scene and identify visible leads.
                        </div>
                      </div>
                    </div>
                    <div className="w-8 h-8 rounded-lg bg-teal-600 group-hover:bg-teal-700 text-white flex items-center justify-center shrink-0 transition">
                      <ArrowRight className="w-4 h-4" />
                    </div>
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Live System Status Bar */}
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs px-5 py-3.5 flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
              <span
                className={`w-2.5 h-2.5 rounded-full ${
                  sys.backend === "Connected" && sys.mongodb === "Connected"
                    ? "bg-emerald-500"
                    : "bg-amber-500"
                }`}
              />
              <span>System Status:</span>
            </div>

            <div className="flex flex-wrap items-center gap-5 text-xs text-slate-600">
              <div className="flex items-center gap-2">
                <Server className="w-4 h-4 text-slate-400" />
                <span>Backend:</span>
                {statusPill(sys.backend)}
              </div>
              <div className="flex items-center gap-2" title={sys.mongodb_message || ""}>
                <Database className="w-4 h-4 text-slate-400" />
                <span>MongoDB:</span>
                {statusPill(sys.mongodb)}
              </div>
              <div className="flex items-center gap-2" title={sys.gemini_message || ""}>
                <Cpu className="w-4 h-4 text-slate-400" />
                <span>Gemini API:</span>
                {statusPill(sys.gemini)}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
