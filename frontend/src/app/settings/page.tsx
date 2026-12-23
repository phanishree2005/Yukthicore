"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type {
  HealthResponse,
  LanguageDescriptor,
  LLMSettingsResponse,
  LLMTestResponse,
} from "@/types/api";
import { Activity, CheckCircle2, Cpu, Settings, XCircle } from "lucide-react";

export default function SettingsPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [languages, setLanguages] = useState<LanguageDescriptor[]>([]);
  const [llmSettings, setLlmSettings] = useState<LLMSettingsResponse | null>(null);
  const [selectedProvider, setSelectedProvider] = useState<string>("groq");
  const [selectedModel, setSelectedModel] = useState<string>("openai/gpt-oss-120b");
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<LLMTestResponse | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => null);
    api.languages().then(setLanguages).catch(() => []);
    api
      .llmSettingsGet()
      .then((res) => {
        setLlmSettings(res);
        setSelectedProvider(res.active_provider);
        setSelectedModel(res.active_model);
      })
      .catch(() => null);
  }, []);

  const activeProviderObj = llmSettings?.providers.find((p) => p.id === selectedProvider);

  const handleProviderChange = (providerId: string) => {
    setSelectedProvider(providerId);
    const found = llmSettings?.providers.find((p) => p.id === providerId);
    if (found) {
      setSelectedModel(found.default_model);
    }
    setTestResult(null);
    setStatusMessage(null);
  };

  const applyProvider = async () => {
    setSaving(true);
    setStatusMessage(null);
    try {
      const updated = await api.llmSettingsUpdate(selectedProvider, selectedModel);
      setLlmSettings(updated);
      setStatusMessage(`Active provider switched to ${updated.active_provider} (${updated.active_model}).`);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Failed to switch provider.");
    } finally {
      setSaving(false);
    }
  };

  const testConnectivity = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await api.llmSettingsTest(selectedProvider, selectedModel);
      setTestResult(res);
    } catch (err) {
      setTestResult({
        provider: selectedProvider,
        model: selectedModel,
        ok: false,
        latency_ms: 0,
        detail: err instanceof Error ? err.message : "Connectivity check failed.",
      });
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="mx-auto flex w-full max-w-[1100px] flex-1 flex-col gap-6 p-4 sm:p-6 text-xs">
      <div className="flex items-center gap-2.5 rounded-xl border border-[#222A35] bg-[#10141A] p-4">
        <Settings className="h-5 w-5 text-[#34D399]" />
        <div>
          <h1 className="text-sm font-semibold text-[#EEF2F6]">Platform Settings & AI Provider Switching</h1>
          <p className="text-[#94A3B8]">
            Switch active LLM provider at runtime using credentials stored securely in backend/.env
          </p>
        </div>
      </div>

      {/* AI Provider Switcher */}
      <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-medium text-[#EEF2F6]">
            <Cpu className="h-4 w-4 text-[#34D399]" />
            <span>Active LLM Provider</span>
          </div>
          {llmSettings && (
            <span className="rounded-full border border-[#059669]/40 bg-[#059669]/15 px-3 py-1 font-mono text-[11px] text-[#34D399]">
              Active: {llmSettings.active_provider} / {llmSettings.active_model}
            </span>
          )}
        </div>

        <div className="grid gap-3 md:grid-cols-3">
          {llmSettings?.providers.map((p) => {
            const isSelected = selectedProvider === p.id;
            return (
              <button
                key={p.id}
                type="button"
                disabled={!p.configured}
                onClick={() => handleProviderChange(p.id)}
                className={`rounded-xl border p-3.5 text-left transition-colors ${
                  isSelected
                    ? "border-[#34D399] bg-[#059669]/10"
                    : "border-[#222A35] bg-[#090B0E] hover:border-[#38BDF8]/50"
                } disabled:opacity-50`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium text-[#EEF2F6]">{p.name}</span>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] ${
                      p.configured
                        ? "bg-[#059669]/20 text-[#34D399]"
                        : "bg-[#161C24] text-[#94A3B8]"
                    }`}
                  >
                    {p.configured ? "Key Ready" : "No Key"}
                  </span>
                </div>
                <div className="mt-1.5 font-mono text-[11px] text-[#94A3B8]">
                  Default: {p.default_model}
                </div>
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-1">
          <div className="flex items-center gap-2">
            <label className="text-[#94A3B8]">Model:</label>
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 font-mono text-xs text-[#EEF2F6] outline-none focus:border-[#059669]"
            >
              {(activeProviderObj?.available_models || [selectedModel]).map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            disabled={saving}
            onClick={applyProvider}
            className="rounded-lg bg-[#059669] px-4 py-1.5 font-medium text-white hover:bg-[#047857] disabled:opacity-50"
          >
            {saving ? "Applying..." : "Apply Provider"}
          </button>

          <button
            type="button"
            disabled={testing}
            onClick={testConnectivity}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#222A35] bg-[#161C24] px-4 py-1.5 font-medium text-[#38BDF8] hover:border-[#38BDF8]/50 disabled:opacity-50"
          >
            <Activity className="h-3.5 w-3.5" />
            {testing ? "Testing..." : "Test Connectivity"}
          </button>
        </div>

        {statusMessage && (
          <div className="rounded-lg border border-[#059669]/40 bg-[#059669]/10 px-3 py-2 text-[#34D399]">
            {statusMessage}
          </div>
        )}

        {testResult && (
          <div
            className={`flex items-center gap-2 rounded-lg border px-3 py-2 ${
              testResult.ok
                ? "border-[#059669]/40 bg-[#059669]/10 text-[#34D399]"
                : "border-rose-500/40 bg-rose-500/10 text-rose-300"
            }`}
          >
            {testResult.ok ? (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            ) : (
              <XCircle className="h-4 w-4 shrink-0" />
            )}
            <span>{testResult.detail}</span>
          </div>
        )}
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-4 space-y-2">
          <div className="font-medium text-[#EEF2F6]">Credential Security</div>
          <p className="text-[#94A3B8]">
            API keys remain strictly in <code className="text-[#34D399]">backend/.env</code> and
            are never serialized to the frontend or persisted in the database.
          </p>
          <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 font-mono text-[#94A3B8]">
            Health Check Provider: {health?.llm_provider || "checking..."} • Configured:{" "}
            {health?.llm_configured ? "Yes" : "No"}
          </div>
        </div>

        <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-4 space-y-2">
          <div className="font-medium text-[#EEF2F6]">Privacy & Retention</div>
          <p className="text-[#94A3B8]">
            YUKTICORE does not store raw submitted source code in the database history table; only
            summary metadata and metrics are persisted. Code executed for validation or benchmarking
            runs in temporary directories that are deleted immediately after completion.
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-4">
        <div className="font-medium text-[#EEF2F6] mb-3">Language Adapter Capability Matrix</div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[#222A35] text-[#94A3B8]">
                <th className="py-2 pr-4">Language</th>
                <th className="py-2 pr-4">Support</th>
                <th className="py-2 pr-4">Parse</th>
                <th className="py-2 pr-4">Compile</th>
                <th className="py-2 pr-4">Bench</th>
                <th className="py-2">Notes</th>
              </tr>
            </thead>
            <tbody>
              {languages.map((l) => (
                <tr key={l.id} className="border-b border-[#222A35]/60">
                  <td className="py-2 pr-4 font-medium text-[#EEF2F6]">{l.name}</td>
                  <td className="py-2 pr-4 font-mono text-[#38BDF8]">{l.support_level}</td>
                  <td className="py-2 pr-4">{l.capabilities.parsing ? "Yes" : "No"}</td>
                  <td className="py-2 pr-4">{l.capabilities.compilation ? "Yes" : "No"}</td>
                  <td className="py-2 pr-4">{l.capabilities.benchmarking ? "Yes" : "No"}</td>
                  <td className="py-2 text-[#94A3B8]">{l.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
