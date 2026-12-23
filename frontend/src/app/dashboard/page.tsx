"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/services/api";
import type { HealthResponse, HistoryItem, LanguageDescriptor } from "@/types/api";
import { Activity, ArrowRight, Cpu, Database, Layers } from "lucide-react";

export default function DashboardPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [languages, setLanguages] = useState<LanguageDescriptor[]>([]);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.health().catch(() => null),
      api.languages().catch(() => []),
      api.historyList().catch(() => []),
    ]).then(([h, l, hist]) => {
      setHealth(h);
      setLanguages(l);
      setHistory(hist);
      setLoading(false);
    });
  }, []);

  const countsByKind = history.reduce<Record<string, number>>((acc, item) => {
    acc[item.kind] = (acc[item.kind] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col gap-6 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-[#EEF2F6]">Engineering Dashboard</h1>
          <p className="text-xs text-[#94A3B8]">
            Live backend telemetry, toolchain availability, and recorded workspace activity
          </p>
        </div>
        <Link
          href="/workspace"
          className="inline-flex items-center gap-1.5 rounded-lg bg-[#059669] px-4 py-2 text-xs font-medium text-white hover:bg-[#047857]"
        >
          Open Workspace
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>

      {/* Overview Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 text-xs">
        <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-4">
          <div className="flex items-center justify-between text-[#94A3B8]">
            <span>Backend Engine</span>
            <Activity className="h-4 w-4 text-[#34D399]" />
          </div>
          <div className="mt-2 text-lg font-semibold text-[#EEF2F6]">
            {loading ? "..." : health ? `Online v${health.version}` : "Offline"}
          </div>
          <div className="mt-1 text-[11px] text-[#94A3B8]">
            {health ? `${health.environment.os} (${health.environment.architecture})` : "Start FastAPI server"}
          </div>
        </div>

        <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-4">
          <div className="flex items-center justify-between text-[#94A3B8]">
            <span>Recorded Operations</span>
            <Database className="h-4 w-4 text-[#38BDF8]" />
          </div>
          <div className="mt-2 text-lg font-semibold text-[#EEF2F6]">{history.length}</div>
          <div className="mt-1 text-[11px] text-[#94A3B8]">
            Analyze: {countsByKind.analyze || 0} • Bench: {countsByKind.benchmark || 0} • GPU:{" "}
            {countsByKind.gpu || 0}
          </div>
        </div>

        <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-4">
          <div className="flex items-center justify-between text-[#94A3B8]">
            <span>Language Adapters</span>
            <Layers className="h-4 w-4 text-[#34D399]" />
          </div>
          <div className="mt-2 text-lg font-semibold text-[#EEF2F6]">{languages.length}</div>
          <div className="mt-1 text-[11px] text-[#94A3B8]">
            Full: {languages.filter((l) => l.support_level === "full").length} • Partial/Static:{" "}
            {languages.filter((l) => l.support_level === "partial" || l.support_level === "static_only").length}
          </div>
        </div>

        <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-4">
          <div className="flex items-center justify-between text-[#94A3B8]">
            <span>Active Toolchains</span>
            <Cpu className="h-4 w-4 text-[#38BDF8]" />
          </div>
          <div className="mt-2 text-lg font-semibold text-[#EEF2F6]">
            {health
              ? Object.values(health.toolchains).filter((t) => t.available).length
              : 0}{" "}
            / {health ? Object.keys(health.toolchains).length : 0}
          </div>
          <div className="mt-1 text-[11px] text-[#94A3B8]">
            LLM: {health?.llm_configured ? health.llm_provider : "Deterministic Fallback"}
          </div>
        </div>
      </div>

      {/* Recent Activity & Toolchains */}
      <div className="grid gap-4 lg:grid-cols-12 text-xs">
        <div className="lg:col-span-7 rounded-xl border border-[#222A35] bg-[#10141A] p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-medium text-[#EEF2F6]">Recent Activity</h2>
            <Link href="/history" className="text-[#34D399] hover:underline">
              View all
            </Link>
          </div>
          {history.length === 0 ? (
            <div className="rounded-lg border border-dashed border-[#222A35] p-6 text-center text-[#94A3B8]">
              No recorded analyses or benchmarks yet. Run an analysis in the Workspace or Benchmark
              Lab to populate real history.
            </div>
          ) : (
            <div className="space-y-2">
              {history.slice(0, 8).map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-2.5"
                >
                  <div>
                    <div className="font-medium text-[#EEF2F6]">{item.title}</div>
                    <div className="text-[11px] text-[#94A3B8]">{item.summary}</div>
                  </div>
                  <span className="font-mono text-[11px] text-[#38BDF8]">{item.language}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-5 rounded-xl border border-[#222A35] bg-[#10141A] p-4">
          <h2 className="font-medium text-[#EEF2F6] mb-3">Detected Host Toolchains</h2>
          <div className="space-y-2">
            {health &&
              Object.entries(health.toolchains).map(([name, info]) => (
                <div
                  key={name}
                  className="flex items-center justify-between rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-2"
                >
                  <div>
                    <div className="font-mono text-[#EEF2F6]">{name}</div>
                    {info.version && (
                      <div className="text-[11px] text-[#94A3B8] truncate max-w-[260px]">
                        {info.version}
                      </div>
                    )}
                  </div>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                      info.available
                        ? "bg-[#059669]/20 text-[#34D399]"
                        : "bg-[#161C24] text-[#94A3B8]"
                    }`}
                  >
                    {info.available ? "Available" : "Unavailable"}
                  </span>
                </div>
              ))}
          </div>
        </div>
      </div>
    </div>
  );
}
