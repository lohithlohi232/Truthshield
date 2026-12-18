import React from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";

const STYLES = {
  error: "bg-red-50 border-red-200 text-red-800",
  success: "bg-emerald-50 border-emerald-200 text-emerald-800",
  info: "bg-sky-50 border-sky-200 text-sky-800",
  warning: "bg-amber-50 border-amber-200 text-amber-800",
};

export default function AlertBanner({ type = "info", message, onDismiss, className = "" }) {
  if (!message) return null;

  const Icon =
    type === "error" || type === "warning"
      ? AlertCircle
      : type === "success"
      ? CheckCircle2
      : Info;

  return (
    <div
      className={`flex items-start gap-2.5 rounded-xl border px-4 py-3 text-sm ${
        STYLES[type] || STYLES.info
      } ${className}`}
      role="alert"
    >
      <Icon className="w-4 h-4 mt-0.5 shrink-0" />
      <div className="flex-1 leading-relaxed">{message}</div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="p-0.5 rounded hover:bg-black/5 transition"
          aria-label="Dismiss"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  );
}
