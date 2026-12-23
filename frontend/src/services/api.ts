import type {
  AnalyzeResponse,
  BenchmarkResponse,
  CompilerAnalysisResponse,
  GPUAnalysisResponse,
  HealthResponse,
  HistoryItem,
  HumanizeResponse,
  IRResponse,
  LanguageDescriptor,
  LLMSettingsResponse,
  LLMTestResponse,
  OptimizeResponse,
  ValidationResponse,
} from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthResponse>("/api/v1/health"),
  languages: () => request<LanguageDescriptor[]>("/api/v1/languages"),
  analyze: (code: string, language = "auto", filename?: string) =>
    request<AnalyzeResponse>("/api/v1/analyze", {
      method: "POST",
      body: JSON.stringify({ code, language, filename }),
    }),
  humanize: (code: string, language = "auto", mode = "clean_readable") =>
    request<HumanizeResponse>("/api/v1/humanize", {
      method: "POST",
      body: JSON.stringify({ code, language, mode }),
    }),
  optimize: (code: string, language = "auto") =>
    request<OptimizeResponse>("/api/v1/optimize", {
      method: "POST",
      body: JSON.stringify({ code, language }),
    }),
  validate: (
    original_code: string,
    transformed_code: string | null,
    language = "auto",
    test_cases: { name: string; stdin: string }[] = []
  ) =>
    request<ValidationResponse>("/api/v1/validate", {
      method: "POST",
      body: JSON.stringify({ original_code, transformed_code, language, test_cases }),
    }),
  compilerAnalyze: (code: string, language = "auto") =>
    request<CompilerAnalysisResponse>("/api/v1/compiler/analyze", {
      method: "POST",
      body: JSON.stringify({ code, language }),
    }),
  compilerIR: (code: string, language = "auto", opt_level = "-O2") =>
    request<IRResponse>("/api/v1/compiler/ir", {
      method: "POST",
      body: JSON.stringify({ code, language, opt_level }),
    }),
  gpuAnalyze: (code: string) =>
    request<GPUAnalysisResponse>("/api/v1/gpu/analyze", {
      method: "POST",
      body: JSON.stringify({ code }),
    }),
  benchmarkRun: (
    original_code: string,
    optimized_code: string | null,
    language = "auto",
    iterations = 5,
    stdin = "",
    opt_level = "-O2"
  ) =>
    request<BenchmarkResponse>("/api/v1/benchmark/run", {
      method: "POST",
      body: JSON.stringify({
        original_code,
        optimized_code,
        language,
        iterations,
        stdin,
        opt_level,
      }),
    }),
  historyList: (kind?: string) =>
    request<HistoryItem[]>(`/api/v1/history${kind ? `?kind=${encodeURIComponent(kind)}` : ""}`),
  historyCreate: (item: {
    kind: string;
    language: string;
    title: string;
    status: string;
    summary: string;
    metrics?: Record<string, unknown>;
  }) =>
    request<HistoryItem>("/api/v1/history", {
      method: "POST",
      body: JSON.stringify(item),
    }),
  historyDelete: (id: number) =>
    request<{ deleted: boolean; id: number }>(`/api/v1/history/${id}`, {
      method: "DELETE",
    }),
  llmSettingsGet: () => request<LLMSettingsResponse>("/api/v1/settings/llm"),
  llmSettingsUpdate: (provider: string, model?: string) =>
    request<LLMSettingsResponse>("/api/v1/settings/llm", {
      method: "POST",
      body: JSON.stringify({ provider, model }),
    }),
  llmSettingsTest: (provider?: string, model?: string) =>
    request<LLMTestResponse>("/api/v1/settings/llm/test", {
      method: "POST",
      body: JSON.stringify({ provider, model }),
    }),
};
