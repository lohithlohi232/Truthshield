import React from "react";
import { Link, Navigate } from "react-router-dom";
import {
  ShieldCheck,
  Image as ImageIcon,
  FileText,
  Search,
  FileSpreadsheet,
  ArrowRight,
  Lock,
  Info,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const FEATURES = [
  {
    icon: ImageIcon,
    title: "Image Analysis",
    description:
      "Extract EXIF/GPS metadata programmatically and run AI-assisted visual screening for possible synthetic or manipulation indicators.",
    color: "bg-teal-50 text-teal-600",
  },
  {
    icon: FileText,
    title: "Document Analysis",
    description:
      "Inspect PDF, DOC, and DOCX metadata, structure, and text for formatting or metadata discrepancies.",
    color: "bg-sky-50 text-sky-600",
  },
  {
    icon: Search,
    title: "Image Investigation",
    description:
      "Generate structured scene-level observations, visible evidence lists, and cautious investigation leads.",
    color: "bg-indigo-50 text-indigo-600",
  },
  {
    icon: FileSpreadsheet,
    title: "Formal PDF Reports",
    description:
      "Compile module-specific ReportLab PDF screening reports stored securely for authorized preview and download.",
    color: "bg-emerald-50 text-emerald-600",
  },
];

export default function Landing() {
  const { isAuthenticated, loading } = useAuth();

  if (!loading && isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <div className="min-h-screen bg-[#0B192C] text-white flex flex-col">
      {/* Header */}
      <header className="border-b border-white/10">
        <div className="max-w-6xl mx-auto px-5 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img src="/logo.png" alt="TruthShield AI" className="w-9 h-9 rounded-xl" />
            <div>
              <span className="font-bold text-lg tracking-tight block leading-none">
                TruthShield AI
              </span>
              <span className="text-[11px] text-teal-300/90">
                Digital Forensics Screening System
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="px-4 py-2 rounded-xl text-sm font-medium text-slate-200 hover:text-white hover:bg-white/10 transition"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="px-4 py-2 rounded-xl text-sm font-semibold bg-teal-600 hover:bg-teal-500 text-white shadow-sm transition"
            >
              Create Account
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <main className="flex-1">
        <section className="max-w-6xl mx-auto px-5 pt-16 pb-14 text-center">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-teal-500/15 border border-teal-400/30 text-teal-200 text-xs font-medium mb-6">
            <ShieldCheck className="w-4 h-4 text-teal-400" />
            <span>AI-Assisted Preliminary Digital Forensics Screening</span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-white max-w-3xl mx-auto leading-tight">
            Screen Images & Documents with Structured AI Forensics Workflows
          </h1>

          <p className="mt-5 text-base sm:text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
            TruthShield AI combines programmatic metadata extraction, Google Gemini
            visual and document screening, scene-level investigation documentation,
            and ReportLab PDF reporting in a secure local workspace.
          </p>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
            <Link
              to="/register"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-teal-600 hover:bg-teal-500 text-white font-semibold text-sm shadow-lg shadow-teal-950/40 transition"
            >
              <span>Get Started</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-white font-medium text-sm transition"
            >
              <Lock className="w-4 h-4 text-teal-300" />
              <span>Sign In to Workspace</span>
            </Link>
          </div>
        </section>

        {/* Feature Grid */}
        <section className="max-w-6xl mx-auto px-5 pb-14">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {FEATURES.map((feat) => {
              const Icon = feat.icon;
              return (
                <div
                  key={feat.title}
                  className="rounded-2xl bg-white/5 border border-white/10 p-5 hover:bg-white/8 transition"
                >
                  <div
                    className={`w-10 h-10 rounded-xl flex items-center justify-center mb-4 ${feat.color}`}
                  >
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="text-base font-semibold text-white mb-2">
                    {feat.title}
                  </h3>
                  <p className="text-xs text-slate-300 leading-relaxed">
                    {feat.description}
                  </p>
                </div>
              );
            })}
          </div>

          <div className="mt-8 rounded-2xl bg-slate-900/70 border border-white/10 px-5 py-4 flex items-start gap-3 max-w-4xl mx-auto">
            <Info className="w-5 h-5 text-teal-400 shrink-0 mt-0.5" />
            <p className="text-xs text-slate-300 leading-relaxed">
              <strong className="text-white">Screening Scope Notice:</strong>{" "}
              TruthShield AI provides preliminary AI-assisted observations and
              programmatic metadata extraction to assist human review. Screening
              results are not definitive forensic proof or legal authenticity verdicts.
            </p>
          </div>
        </section>
      </main>

      <footer className="border-t border-white/10 py-5 text-center text-xs text-slate-400">
        TruthShield AI — Local MongoDB &amp; Python FastAPI Digital Forensics Screening System
      </footer>
    </div>
  );
}
