import React from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LabelList,
} from "recharts";
import { BarChart3 } from "lucide-react";

const COLORS = ["#0D9488", "#0284C7", "#6366F1"];

export default function AnalysisChart({ data }) {
  const safeData = Array.isArray(data) ? data : [];
  const hasAny = safeData.some((item) => item.count > 0);

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col">
      <div className="flex items-center gap-2 mb-1">
        <BarChart3 className="w-5 h-5 text-teal-600" />
        <h2 className="text-base font-bold text-slate-900">Analysis Overview</h2>
      </div>
      <p className="text-xs text-slate-500 mb-5">
        Number of analyses recorded by module for the selected period.
      </p>

      <div className="h-64 w-full">
        {!hasAny ? (
          <div className="h-full rounded-xl bg-slate-50 border border-dashed border-slate-200 flex flex-col items-center justify-center text-center px-4">
            <BarChart3 className="w-8 h-8 text-slate-300 mb-2" />
            <p className="text-sm font-medium text-slate-600">
              No analysis records yet
            </p>
            <p className="text-xs text-slate-400 mt-1">
              Upload an image or document using Quick Access to see real-time module activity.
            </p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={safeData}
              margin={{ top: 20, right: 16, left: -12, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis
                dataKey="module"
                tick={{ fill: "#334155", fontSize: 12, fontWeight: 500 }}
                axisLine={{ stroke: "#CBD5E1" }}
                tickLine={false}
              />
              <YAxis
                allowDecimals={false}
                tick={{ fill: "#64748B", fontSize: 12 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                cursor={{ fill: "#F1F5F9" }}
                contentStyle={{
                  borderRadius: "12px",
                  border: "1px solid #E2E8F0",
                  boxShadow: "0 4px 12px rgba(15,23,42,0.08)",
                  fontSize: "12px",
                }}
              />
              <Bar dataKey="count" name="Analyses" radius={[8, 8, 0, 0]} maxBarSize={76}>
                {safeData.map((entry, idx) => (
                  <Cell key={entry.module} fill={COLORS[idx % COLORS.length]} />
                ))}
                <LabelList
                  dataKey="count"
                  position="top"
                  style={{ fill: "#0F172A", fontSize: 13, fontWeight: 700 }}
                />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
