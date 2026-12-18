import React, { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Clock,
  Code2,
  Cpu,
  Database,
  Eye,
  EyeOff,
  Info,
  KeyRound,
  Loader2,
  Play,
  RefreshCw,
  Server,
  Settings as SettingsIcon,
  ShieldCheck,
  Trash2,
  XCircle,
} from "lucide-react";
import AlertBanner from "../components/common/AlertBanner";
import { analysisService } from "../services/analysisService";
import { getErrorMessage } from "../services/api";

export default function Settings() {
  const [statusData, setStatusData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const [apiKeyInput, setApiKeyInput] = useState("");
  const [showKeyInput, setShowKeyInput] = useState(false);
  const [testing, setTesting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [removing, setRemoving] = useState(false);

  const [error, setError] = useState("");
  const [actionResult, setActionResult] = useState(null);

  const loadStatus = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError("");
    try {
      const res = await analysisService.getSettingsStatus();
      setStatusData(res);
    } catch (err) {
      setError(getErrorMessage(err, "Unable to retrieve live system connection status."));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadStatus(false);
  }, [loadStatus]);

  const handleTestConnection = async () => {
    setError("");
    setActionResult(null);
    setTesting(true);
    try {
      const res = await analysisService.testGeminiKey(apiKeyInput.trim());
      setActionResult({
        type: res.valid ? "success" : "error",
        message: `${res.status}: ${res.message}`,
      });
    } catch (err) {
      setActionResult({
        type: "error",
        message: getErrorMessage(err, "Connection test failed."),
      });
    } finally {
      setTesting(false);
    }
  };

  const handleSaveApiKey = async (e) => {
    e.preventDefault();
    if (!apiKeyInput.trim()) {
      setError("Please enter a Gemini API key to validate and save.");
      return;
    }
    setError("");
    setActionResult(null);
    setSaving(true);
    try {
      const res = await analysisService.updateGeminiKey(apiKeyInput.trim());
      setApiKeyInput("");
      setActionResult({
        type: "success",
        message: `${res.message} (${res.details})`,
      });
      await loadStatus(true);
    } catch (err) {
      setActionResult({
        type: "error",
        message: getErrorMessage(err, "Failed to validate and update Gemini API key."),
      });
    } finally {
      setSaving(false);
    }
  };

  const handleRemoveCustomKey = async () => {
    setError("");
    setActionResult(null);
    setRemoving(true);
    try {
      await analysisService.deleteGeminiKey();
      setActionResult({
        type: "info",
        message: "Custom backup Gemini API key removed.",
      });
      await loadStatus(true);
    } catch (err) {
      setError(getErrorMessage(err, "Failed to remove custom API key."));
    } finally {
      setRemoving(false);
    }
  };

  const connections = statusData?.connections || {};
  const geminiCfg = statusData?.gemini_config || {};

  const statusCards = [
    {
      label: "Backend Server",
      icon: Server,
      info: connections.backend_server,
      accent: "bg-teal-50 text-teal-600",
    },
    {
      label: "API Connection",
      icon: Code2,
      info: connections.api_connection,
      accent: "bg-emerald-50 text-emerald-600",
    },
    {
      label: "MongoDB Database",
      icon: Database,
      info: connections.mongodb,
      accent: "bg-sky-50 text-sky-600",
    },
    {
      label: "Gemini API",
      icon: Cpu,
      info: connections.gemini_api,
      accent: "bg-indigo-50 text-indigo-600",
    },
  ];

  const renderBadge = (connected, label) => (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
        connected
          ? "bg-emerald-100 text-emerald-800"
          : "bg-red-100 text-red-700"
      }`}
    >
      {connected ? (
        <CheckCircle2 className="w-3.5 h-3.5" />
      ) : (
        <XCircle className="w-3.5 h-3.5" />
      )}
      {label || (connected ? "Connected" : "Disconnected")}
    </span>
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-teal-600 text-white flex items-center justify-center shadow-xs">
            <SettingsIcon className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Settings</h1>
            <p className="text-sm text-slate-500">
              Monitor live system connections and manage Gemini API key access.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => loadStatus(true)}
          disabled={refreshing}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 shadow-2xs transition cursor-pointer self-start sm:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin" : ""}`} />
          <span>{refreshing ? "Checking..." : "Refresh Status"}</span>
        </button>
      </div>

      <AlertBanner type="error" message={error} onDismiss={() => setError("")} />

      {/* System Connection Status */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5">
        <h2 className="text-base font-bold text-slate-900 mb-4">
          System Connection Status
        </h2>

        {loading && !statusData ? (
          <div className="py-8 flex items-center justify-center text-sm text-slate-500">
            <Loader2 className="w-5 h-5 text-teal-600 animate-spin mr-2" />
            <span>Running live health checks...</span>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            {statusCards.map((card) => {
              const Icon = card.icon;
              const info = card.info || { connected: false, status: "Disconnected", message: "Check unavailable." };
              return (
                <div
                  key={card.label}
                  className="rounded-xl border border-slate-200 p-4 flex flex-col justify-between bg-slate-50/40"
                >
                  <div className="flex items-start gap-3">
                    <div className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${card.accent}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                    <div className="min-w-0">
                      <div className="text-sm font-bold text-slate-900 mb-1">
                        {card.label}
                      </div>
                      {renderBadge(info.connected, info.status)}
                    </div>
                  </div>
                  <div className="mt-3 pt-2.5 border-t border-slate-200/70 text-[11px] text-slate-500 space-y-1">
                    <div className="line-clamp-2" title={info.message}>
                      {info.message}
                    </div>
                    <div className="flex items-center gap-1 text-slate-400">
                      <Clock className="w-3 h-3" />
                      <span>
                        Checked:{" "}
                        {statusData?.checked_at
                          ? new Date(statusData.checked_at).toLocaleTimeString()
                          : "—"}
                      </span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Gemini API Configuration */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 space-y-5">
        <div>
          <h2 className="text-base font-bold text-slate-900">
            Gemini API Configuration
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Manage primary and backup/custom Gemini API keys. Keys are encrypted at rest on the backend and never exposed in full.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Left Column: Primary & Backup Status */}
          <div className="lg:col-span-7 space-y-4">
            <div className="rounded-xl border border-slate-200 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <div className="text-sm font-bold text-slate-900">
                  Primary Gemini API (.env)
                </div>
                <div className="text-xs text-slate-500 mt-0.5">
                  Masked key:{" "}
                  <span className="font-mono font-semibold text-slate-700">
                    {geminiCfg.primary_masked || "Not Configured"}
                  </span>
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {renderBadge(
                  geminiCfg.primary_status?.connected,
                  geminiCfg.primary_status?.status_label
                )}
                {connections.gemini_api?.active_source === "primary" && (
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-700">
                    In Use
                  </span>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <div className="text-sm font-bold text-slate-900">
                  Backup / Custom Gemini API
                </div>
                <div className="text-xs text-slate-500 mt-0.5">
                  Masked key:{" "}
                  <span className="font-mono font-semibold text-slate-700">
                    {geminiCfg.custom_masked || "Not Configured"}
                  </span>
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {renderBadge(
                  geminiCfg.custom_status?.connected,
                  geminiCfg.custom_status?.status_label
                )}
                {connections.gemini_api?.active_source === "custom" ? (
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-teal-100 text-teal-800">
                    In Use
                  </span>
                ) : geminiCfg.custom_configured ? (
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-indigo-100 text-indigo-700">
                    Fallback Ready
                  </span>
                ) : null}
                {geminiCfg.custom_configured && (
                  <button
                    type="button"
                    onClick={handleRemoveCustomKey}
                    disabled={removing}
                    className="p-1.5 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50 transition cursor-pointer"
                    title="Remove custom API key"
                    aria-label="Remove custom API key"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                )}
              </div>
            </div>

            <div className="rounded-xl bg-emerald-50/70 border border-emerald-200 p-4 flex items-start gap-3">
              <ShieldCheck className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
              <div className="text-xs text-slate-700 leading-relaxed">
                <div className="font-bold text-slate-900 mb-0.5">
                  Automatic Fallback &amp; Quota Note
                </div>
                <p>
                  If the Primary Gemini API key is unconfigured, reaches quota, expires,
                  or becomes unavailable, TruthShield AI automatically tries your
                  validated Backup / Custom Gemini API key without requiring a restart.
                </p>
                {geminiCfg.quota_note && (
                  <p className="mt-1.5 text-slate-600">{geminiCfg.quota_note}</p>
                )}
              </div>
            </div>
          </div>

          {/* Right Column: Custom Key Input Form */}
          <div className="lg:col-span-5 rounded-xl border border-slate-200 p-4 bg-slate-50/50 flex flex-col justify-between">
            <form onSubmit={handleSaveApiKey} className="space-y-4">
              <div>
                <div className="flex items-center gap-2 text-sm font-bold text-slate-900 mb-1">
                  <KeyRound className="w-4 h-4 text-teal-600" />
                  <span>Custom Gemini API Key</span>
                </div>
                <p className="text-xs text-slate-500 leading-relaxed">
                  Enter a Gemini API key to test connectivity or save securely on the backend.
                  If validation fails, your previous working key is retained.
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Gemini API Key
                </label>
                <div className="relative">
                  <KeyRound className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type={showKeyInput ? "text" : "password"}
                    value={apiKeyInput}
                    onChange={(e) => setApiKeyInput(e.target.value)}
                    placeholder="Enter Gemini API Key"
                    autoComplete="off"
                    className="w-full pl-9 pr-10 py-2.5 rounded-xl border border-slate-300 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                  />
                  <button
                    type="button"
                    onClick={() => setShowKeyInput((prev) => !prev)}
                    className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600"
                    aria-label="Toggle API key visibility"
                  >
                    {showKeyInput ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {actionResult && (
                <AlertBanner
                  type={actionResult.type}
                  message={actionResult.message}
                  onDismiss={() => setActionResult(null)}
                />
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <button
                  type="submit"
                  disabled={saving || testing}
                  className="py-2.5 px-3 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-xs font-semibold flex items-center justify-center gap-1.5 transition cursor-pointer"
                >
                  {saving ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <KeyRound className="w-3.5 h-3.5" />
                  )}
                  <span>{saving ? "Validating..." : "Add / Update API Key"}</span>
                </button>
                <button
                  type="button"
                  onClick={handleTestConnection}
                  disabled={testing || saving}
                  className="py-2.5 px-3 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-60 text-slate-700 text-xs font-semibold flex items-center justify-center gap-1.5 transition cursor-pointer"
                >
                  {testing ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Play className="w-3.5 h-3.5" />
                  )}
                  <span>{testing ? "Testing..." : "Test Connection"}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>

      <div className="bg-sky-50/80 border border-sky-200 rounded-xl px-4 py-3 flex items-center gap-2.5 text-xs text-slate-700">
        <Info className="w-4 h-4 text-sky-600 shrink-0" />
        <span>
          API keys are encrypted and stored exclusively on the backend and are never exposed in frontend code or logs.
        </span>
      </div>
    </div>
  );
}
