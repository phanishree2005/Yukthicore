"use client";

import { useState } from "react";
import { CodeEditor } from "@/components/editor/CodeEditor";
import { api } from "@/services/api";
import type { GPUAnalysisResponse } from "@/types/api";
import { Cpu, Play, ShieldAlert } from "lucide-react";

const SAMPLE_CUDA = `#include <cuda_runtime.h>

__global__ void matrixScale(const float* in, float* out, int stride, int n) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (threadIdx.x % 2 == 0) {
        __syncthreads();
    }
    if (idx < n) {
        out[idx * stride] = in[idx * stride] * 2.0f;
    }
}

int main() {
    float *d_in = nullptr, *d_out = nullptr;
    for (int i = 0; i < 4; ++i) {
        cudaMemcpy(d_in, d_out, 1024, cudaMemcpyHostToDevice);
    }
    matrixScale<<<16, 100>>>(d_in, d_out, 4, 1600);
    return 0;
}
`;

export default function GPUPage() {
  const [code, setCode] = useState(SAMPLE_CUDA);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GPUAnalysisResponse | null>(null);

  const runAnalysis = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.gpuAnalyze(code);
      setResult(res);
      api
        .historyCreate({
          kind: "gpu",
          language: "cuda",
          title: "CUDA Kernel Analysis",
          status: res.analysis_mode,
          summary: `${res.kernels.length} kernel(s), ${res.findings.length} static GPU finding(s).`,
          metrics: { gpu_available: res.gpu_available, findings: res.findings.length },
        })
        .catch(() => {});
    } catch (err) {
      setError(err instanceof Error ? err.message : "GPU analysis failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col gap-4 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#222A35] bg-[#10141A] p-4">
        <div className="flex items-center gap-2.5">
          <Cpu className="h-5 w-5 text-[#34D399]" />
          <div>
            <h1 className="text-sm font-semibold text-[#EEF2F6]">
              YUKTI GPU Intelligence — NVIDIA CUDA C++
            </h1>
            <p className="text-xs text-[#94A3B8]">
              Kernel extraction, warp coalescing, shared-memory, divergence, and PCIe transfer checks
            </p>
          </div>
        </div>
        <button
          type="button"
          disabled={loading}
          onClick={runAnalysis}
          className="inline-flex items-center gap-1.5 rounded-lg bg-[#059669] px-4 py-1.5 text-xs font-medium text-white hover:bg-[#047857] disabled:opacity-50"
        >
          <Play className="h-3.5 w-3.5" />
          {loading ? "Analyzing CUDA..." : "Analyze CUDA Code"}
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="grid flex-1 gap-4 lg:grid-cols-12 min-h-[580px]">
        <div className="lg:col-span-6 overflow-hidden rounded-xl border border-[#222A35] bg-[#10141A] flex flex-col">
          <div className="border-b border-[#222A35] px-4 py-2 text-xs text-[#94A3B8]">
            CUDA C++ Source (.cu)
          </div>
          <div className="flex-1 min-h-[500px]">
            <CodeEditor value={code} onChange={setCode} language="cuda" />
          </div>
        </div>

        <div className="lg:col-span-6 overflow-y-auto rounded-xl border border-[#222A35] bg-[#10141A] p-4 space-y-4 text-xs">
          {!result ? (
            <div className="text-[#94A3B8]">
              Click <strong className="text-[#EEF2F6]">Analyze CUDA Code</strong> to inspect
              kernels, launch configurations, memory coalescing, and NVIDIA toolchain status.
            </div>
          ) : (
            <>
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 flex items-start gap-2 text-amber-200">
                <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{result.honest_status_note}</span>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                  <div className="text-[#94A3B8]">Mode</div>
                  <div className="mt-1 font-semibold text-[#38BDF8]">{result.analysis_mode}</div>
                </div>
                <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                  <div className="text-[#94A3B8]">NVIDIA GPU</div>
                  <div className="mt-1 font-semibold text-[#EEF2F6]">
                    {result.gpu_available ? "Detected" : "Not Detected"}
                  </div>
                </div>
                <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                  <div className="text-[#94A3B8]">Kernels</div>
                  <div className="mt-1 font-semibold text-[#34D399]">{result.kernels.length}</div>
                </div>
                <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                  <div className="text-[#94A3B8]">Findings</div>
                  <div className="mt-1 font-semibold text-amber-300">{result.findings.length}</div>
                </div>
              </div>

              {result.kernels.length > 0 && (
                <div>
                  <div className="font-medium text-[#EEF2F6] mb-2">Detected Kernels</div>
                  <div className="space-y-2">
                    {result.kernels.map((k, i) => (
                      <div
                        key={i}
                        className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 flex flex-wrap items-center justify-between gap-2"
                      >
                        <span className="font-mono text-[#34D399]">
                          {k.qualifier} {k.name} (L{k.line})
                        </span>
                        <span className="text-[#94A3B8]">
                          Shared: {k.uses_shared_memory ? "Yes" : "No"} • Sync:{" "}
                          {k.uses_syncthreads ? "Yes" : "No"} • Bounds Check:{" "}
                          {k.has_bounds_check ? "Yes" : "No"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <div className="font-medium text-[#EEF2F6] mb-2">
                  Static Optimization Findings ({result.findings.length})
                </div>
                <div className="space-y-2">
                  {result.findings.map((f, i) => (
                    <div
                      key={i}
                      className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-[#EEF2F6]">{f.title}</span>
                        <span className="font-mono text-[#38BDF8]">
                          L{f.line} • {f.category}
                        </span>
                      </div>
                      <p className="text-[#94A3B8]">{f.detail}</p>
                      <p className="text-[#34D399]">{f.recommendation}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <div className="font-medium text-[#EEF2F6] mb-2">Toolchain Availability</div>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {Object.entries(result.toolchain_status).map(([name, info]) => (
                    <div
                      key={name}
                      className="rounded-lg border border-[#222A35] bg-[#090B0E] p-2.5 flex items-center justify-between"
                    >
                      <span className="font-mono text-[#EEF2F6]">{name}</span>
                      <span className={info.available ? "text-[#34D399]" : "text-[#94A3B8]"}>
                        {info.available ? "Ready" : "Absent"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
