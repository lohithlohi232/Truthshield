import React from "react";
import { ArrowRight, Layers } from "lucide-react";

export default function WorkflowCard({ title = "Analysis Workflow", steps }) {
  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 flex flex-col justify-between">
      <div className="flex items-center gap-2 text-sm font-semibold text-slate-800 mb-4">
        <Layers className="w-4 h-4 text-teal-600" />
        <span>{title}</span>
      </div>
      <div className="flex items-center justify-between gap-1 sm:gap-2 overflow-x-auto pb-1">
        {steps.map((step, index) => {
          const Icon = step.icon;
          const toneClasses = step.active
            ? "bg-teal-50 border-teal-200 text-teal-700"
            : step.done
            ? "bg-emerald-50 border-emerald-200 text-emerald-700"
            : "bg-slate-50 border-slate-200 text-slate-500";
          return (
            <React.Fragment key={step.label}>
              <div className="flex flex-col items-center text-center min-w-[68px]">
                <div
                  className={`w-11 h-11 rounded-full border flex items-center justify-center mb-2 transition-colors ${toneClasses}`}
                >
                  <Icon className="w-5 h-5" />
                </div>
                <span className="text-[11px] font-medium text-slate-700 leading-tight">
                  {step.label}
                </span>
              </div>
              {index < steps.length - 1 && (
                <ArrowRight className="w-4 h-4 text-slate-300 shrink-0 -mt-5" />
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
}
