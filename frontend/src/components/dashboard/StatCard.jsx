import React from "react";

export default function StatCard({ title, value, icon: Icon, accent = "teal", subtitle }) {
  const accentMap = {
    teal: "bg-teal-50 text-teal-600",
    sky: "bg-sky-50 text-sky-600",
    indigo: "bg-indigo-50 text-indigo-600",
    emerald: "bg-emerald-50 text-emerald-600",
    amber: "bg-amber-50 text-amber-600",
    rose: "bg-rose-50 text-rose-600",
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-4 flex flex-col justify-between">
      <div className="flex items-start justify-between gap-2 mb-3">
        <div className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ${accentMap[accent] || accentMap.teal}`}>
          <Icon className="w-4.5 h-4.5" />
        </div>
        <span className="text-xs font-medium text-slate-600 text-right leading-snug">
          {title}
        </span>
      </div>
      <div>
        <div className="text-2xl font-bold text-slate-900 tabular-nums">
          {value ?? 0}
        </div>
        {subtitle && (
          <div className="text-[11px] text-slate-400 mt-1">{subtitle}</div>
        )}
      </div>
    </div>
  );
}
