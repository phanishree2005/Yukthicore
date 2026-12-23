"use client";

import { useState } from "react";
import { CodeEditor } from "@/components/editor/CodeEditor";
import { api } from "@/services/api";
import type { BenchmarkResponse } from "@/types/api";
import { Gauge, Play } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const SAMPLE_ORIG = `total = 0
for i in range(10000):
    total += i * i
`;

const SAMPLE_OPT = `n = 10000
total = n * (n - 1) * (2 * n - 1) // 6
`;

export default function BenchmarksPage() {
  const [originalCode, setOriginalCode] = useState(SAMPLE_ORIG);
  const [optimizedCode, setOptimizedCode] = useState(SAMPLE_OPT);
  const [language, setLanguage] = useState("python");
  const [iterations, setIterations] = useState(5);
  const [optLevel, setOptLevel] = useState("-O2");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BenchmarkResponse | null>(null);

  const runBench = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.benchmarkRun(
        originalCode,
        optimizedCode.trim() ? optimizedCode : null,
        language,
        iterations,
        "",
        optLevel
      );
      setResult(res);
      if (res.original.success) {
        api
          .historyCreate({
            kind: "benchmark",
            language: res.language,
            title: `Benchmark (${res.language})`,
            status: "ok",
            summary: `Orig mean: ${res.original.mean_ms} ms${
              res.optimized?.mean_ms ? ` | Opt mean: ${res.optimized.mean_ms} ms` : ""
            }`,
            metrics: {
              orig_mean_ms: res.original.mean_ms,
              opt_mean_ms: res.optimized?.mean_ms ?? null,
              speedup: res.speedup_factor ?? null,
            },
          })
          .catch(() => {});
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Benchmark failed");
    } finally {
      setLoading(false);
    }
  };

  const chartData =
    result && result.original.success
      ? result.original.runs_ms.map((ms, idx) => ({
          run: `Run ${idx + 1}`,
          Original: ms,
          Optimized: result.optimized?.runs_ms?.[idx] ?? undefined,
        }))
      : [];

  return (
    <div className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col gap-4 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#222A35] bg-[#10141A] p-4">
        <div className="flex items-center gap-2.5">
          <Gauge className="h-5 w-5 text-[#34D399]" />
          <div>
            <h1 className="text-sm font-semibold text-[#EEF2F6]">Benchmark Lab</h1>
            <p className="text-xs text-[#94A3B8]">
              Genuine multi-run timing and memory measurement in isolated subprocesses
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 text-xs text-[#EEF2F6]"
          >
            <option value="python">Python</option>
            <option value="cpp">C++ (g++)</option>
          </select>

          <select
            value={iterations}
            onChange={(e) => setIterations(Number(e.target.value))}
            className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 text-xs text-[#EEF2F6]"
          >
            <option value={3}>3 runs</option>
            <option value={5}>5 runs</option>
            <option value={10}>10 runs</option>
          </select>

          {language === "cpp" && (
            <select
              value={optLevel}
              onChange={(e) => setOptLevel(e.target.value)}
              className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 text-xs text-[#EEF2F6]"
            >
              <option value="-O0">-O0</option>
              <option value="-O2">-O2</option>
              <option value="-O3">-O3</option>
            </select>
          )}

          <button
            type="button"
            disabled={loading}
            onClick={runBench}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#059669] px-4 py-1.5 text-xs font-medium text-white hover:bg-[#047857] disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {loading ? "Benchmarking..." : "Run Benchmark"}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="overflow-hidden rounded-xl border border-[#222A35] bg-[#10141A]">
          <div className="border-b border-[#222A35] px-4 py-2 text-xs text-[#94A3B8]">
            Original Implementation
          </div>
          <div className="h-[240px]">
            <CodeEditor value={originalCode} onChange={setOriginalCode} language={language} />
          </div>
        </div>
        <div className="overflow-hidden rounded-xl border border-[#222A35] bg-[#10141A]">
          <div className="border-b border-[#222A35] px-4 py-2 text-xs text-[#94A3B8]">
            Optimized Candidate (Optional)
          </div>
          <div className="h-[240px]">
            <CodeEditor value={optimizedCode} onChange={setOptimizedCode} language={language} />
          </div>
        </div>
      </div>

      {result && (
        <div className="grid gap-4 lg:grid-cols-12">
          <div className="lg:col-span-5 rounded-xl border border-[#222A35] bg-[#10141A] p-4 space-y-3 text-xs">
            <div className="font-medium text-[#EEF2F6]">Measured Results</div>
            {!result.original.success ? (
              <div className="text-rose-300">{result.original.error}</div>
            ) : (
              <div className="space-y-2">
                <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 space-y-1">
                  <div className="text-[#94A3B8]">Original</div>
                  <div className="font-mono text-[#EEF2F6]">
                    Mean: {result.original.mean_ms} ms • Median: {result.original.median_ms} ms •
                    StdDev: {result.original.stddev_ms} ms
                  </div>
                  {result.original.peak_memory_kb !== null &&
                    result.original.peak_memory_kb !== undefined && (
                      <div className="font-mono text-[#38BDF8]">
                        Peak Memory: {result.original.peak_memory_kb} KB
                      </div>
                    )}
                </div>

                {result.optimized && result.optimized.success && (
                  <div className="rounded-lg border border-[#059669]/40 bg-[#090B0E] p-3 space-y-1">
                    <div className="text-[#34D399]">Optimized</div>
                    <div className="font-mono text-[#EEF2F6]">
                      Mean: {result.optimized.mean_ms} ms • Median: {result.optimized.median_ms}{" "}
                      ms • StdDev: {result.optimized.stddev_ms} ms
                    </div>
                    {result.speedup_factor && (
                      <div className="font-semibold text-[#34D399]">
                        Measured Speedup: {result.speedup_factor}x
                      </div>
                    )}
                  </div>
                )}

                <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 text-[11px] text-[#94A3B8] space-y-1">
                  <div>
                    Runtime: {result.compiler_version} ({result.compiler_flags})
                  </div>
                  <div>
                    Host: {result.environment.os} ({result.environment.architecture})
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="lg:col-span-7 rounded-xl border border-[#222A35] bg-[#10141A] p-4">
            <div className="mb-3 text-xs font-medium text-[#EEF2F6]">
              Per-Run Latency Comparison (ms)
            </div>
            <div className="h-[240px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#222A35" />
                  <XAxis dataKey="run" stroke="#94A3B8" fontSize={11} />
                  <YAxis stroke="#94A3B8" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#090B0E",
                      borderColor: "#222A35",
                      fontSize: "12px",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Bar dataKey="Original" fill="#38BDF8" radius={[4, 4, 0, 0]} />
                  {result.optimized?.success && (
                    <Bar dataKey="Optimized" fill="#34D399" radius={[4, 4, 0, 0]} />
                  )}
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
