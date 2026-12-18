import React from "react";
import { AlertTriangle, CheckCircle2, HelpCircle } from "lucide-react";

export default function AssessmentBadge({ label }) {
  if (!label) {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-600">
        Pending
      </span>
    );
  }

  if (label === "Potentially Suspicious" || label === "Leads Identified") {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-900 border border-amber-200">
        <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
        {label}
      </span>
    );
  }

  if (label === "No Obvious Suspicious Indicators Found" || label === "Completed") {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200">
        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
        {label}
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
      <HelpCircle className="w-3.5 h-3.5 text-slate-500" />
      {label}
    </span>
  );
}
