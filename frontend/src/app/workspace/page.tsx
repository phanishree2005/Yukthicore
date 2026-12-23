"use client";

import { useState } from "react";
import { CodeDiffEditor, CodeEditor } from "@/components/editor/CodeEditor";
import { api } from "@/services/api";
import type {
  AnalyzeResponse,
  HumanizeResponse,
  OptimizeResponse,
  ValidationResponse,
} from "@/types/api";
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  Download,
  FileCode2,
  GitCompare,
  Play,
  ShieldCheck,
  Sparkles,
  Trash2,
  Upload,
  Zap,
} from "lucide-react";

const SAMPLE_PYTHON = `# Initialize variable
data = [1, 2, 3, 4, 5]

def compute_pairs(items):
    # Loop through items
    total = 0
    for i in range(len(items)):
        for j in range(len(items)):
            total += items[i] * items[j]
    if total == None:
        return 0
    return total
    unused_after_return = 123

print(compute_pairs(data))
`;

const HUMANIZE_MODES = [
  { id: "clean_readable", label: "Clean & Readable" },
  { id: "professional", label: "Professional Style" },
  { id: "beginner_friendly", label: "Beginner-Friendly" },
  { id: "idiomatic", label: "Idiomatic Style" },
  { id: "maintainability", label: "Maintainability-Focused" },
  { id: "simplified", label: "Simplified Code" },
];

type ActiveTab = "intelligence" | "diff" | "optimize" | "validate";

export default function WorkspacePage() {
  const [code, setCode] = useState<string>(SAMPLE_PYTHON);
  const [language, setLanguage] = useState<string>("auto");
  const [mode, setMode] = useState<string>("clean_readable");
  const [stdinInput, setStdinInput] = useState<string>("");
  const [activeTab, setActiveTab] = useState<ActiveTab>("intelligence");

  const [loading, setLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [humanized, setHumanized] = useState<HumanizeResponse | null>(null);
  const [optimized, setOptimized] = useState<OptimizeResponse | null>(null);
  const [validation, setValidation] = useState<ValidationResponse | null>(null);
  const [diffViewMode, setDiffViewMode] = useState<"diff" | "output">("output");
  const [optViewMode, setOptViewMode] = useState<"diff" | "output">("output");
  const [copied, setCopied] = useState(false);

  const handleUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        setCode(reader.result);
        setError(null);
      }
    };
    reader.readAsText(file);
  };

  const runAction = async (kind: ActiveTab) => {
    if (!code.trim()) {
      setError("Editor is empty. Paste or upload source code first.");
      return;
    }
    setError(null);
    setLoading(kind);
    setActiveTab(kind);
    try {
      if (kind === "intelligence") {
        const res = await api.analyze(code, language);
        setAnalysis(res);
        api
          .historyCreate({
            kind: "analyze",
            language: res.detected_language,
            title: `Code Analysis (${res.detected_language})`,
            status: res.intelligence.status,
            summary: res.intelligence.maintainability_note,
            metrics: {
              functions: res.structure.functions.length,
              avg_complexity: res.intelligence.avg_cyclomatic_complexity,
              findings: res.intelligence.findings.length,
            },
          })
          .catch(() => {});
      } else if (kind === "diff") {
        const res = await api.humanize(code, language, mode);
        setHumanized(res);
        api
          .historyCreate({
            kind: "humanize",
            language: res.language,
            title: `Humanize (${res.mode_label})`,
            status: res.syntax_valid ? "ok" : "syntax_error",
            summary: `${res.explanations.length} transformation note(s), +${res.diff.added_lines}/-${res.diff.removed_lines} lines.`,
            metrics: { engine: res.engine_used },
          })
          .catch(() => {});
      } else if (kind === "optimize") {
        const res = await api.optimize(code, language);
        setOptimized(res);
        api
          .historyCreate({
            kind: "optimize",
            language: res.language,
            title: `Optimization Scan (${res.language})`,
            status: "ok",
            summary: res.theoretical_summary,
            metrics: { opportunities: res.opportunities.length },
          })
          .catch(() => {});
      } else if (kind === "validate") {
        const candidate = humanized?.transformed_code ?? optimized?.suggested_code ?? null;
        const cases = stdinInput ? [{ name: "custom_stdin", stdin: stdinInput }] : [];
        const res = await api.validate(code, candidate, language, cases);
        setValidation(res);
        api
          .historyCreate({
            kind: "validate",
            language: res.language,
            title: `Validation (${res.language})`,
            status: res.test_status,
            summary: `Compile: ${res.compilation_status} | Comparison: ${res.behavioral_comparison}`,
            metrics: { syntax_valid: res.syntax_valid },
          })
          .catch(() => {});
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(null);
    }
  };

  const transformedOutput = humanized?.transformed_code || optimized?.suggested_code || "";

  const copyTransformed = async () => {
    const target = transformedOutput || code;
    await navigator.clipboard.writeText(target);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const downloadOutput = () => {
    const target = transformedOutput || code;
    const blob = new Blob([target], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `yukticore_output.${language === "cpp" ? "cpp" : language === "cuda" ? "cu" : "py"}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const editorLang =
    language !== "auto" ? language : analysis?.detected_language || "python";

  return (
    <div className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col gap-4 p-4 sm:p-6">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#222A35] bg-[#10141A] p-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 text-xs text-[#EEF2F6] outline-none focus:border-[#059669]"
            aria-label="Language selector"
          >
            <option value="auto">Auto-Detect Language</option>
            <option value="python">Python</option>
            <option value="cpp">C++</option>
            <option value="cuda">CUDA C++</option>
            <option value="c">C</option>
            <option value="typescript">TypeScript</option>
            <option value="javascript">JavaScript</option>
          </select>

          <select
            value={mode}
            onChange={(e) => setMode(e.target.value)}
            className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 text-xs text-[#EEF2F6] outline-none focus:border-[#059669]"
            aria-label="Transformation mode"
          >
            {HUMANIZE_MODES.map((m) => (
              <option key={m.id} value={m.id}>
                Mode: {m.label}
              </option>
            ))}
          </select>

          <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#222A35] bg-[#161C24] px-3 py-1.5 text-xs text-[#EEF2F6] hover:border-[#34D399]/50">
            <Upload className="h-3.5 w-3.5 text-[#34D399]" />
            <span>Upload</span>
            <input type="file" className="hidden" onChange={handleUpload} />
          </label>

          <button
            type="button"
            onClick={() => setCode("")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#222A35] bg-[#161C24] px-3 py-1.5 text-xs text-[#94A3B8] hover:text-rose-400"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Clear
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={loading !== null}
            onClick={() => runAction("intelligence")}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#059669] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[#047857] disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {loading === "intelligence" ? "Analyzing..." : "Analyze"}
          </button>
          <button
            type="button"
            disabled={loading !== null}
            onClick={() => runAction("diff")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#059669]/50 bg-[#059669]/15 px-3.5 py-1.5 text-xs font-medium text-[#34D399] hover:bg-[#059669]/25 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {loading === "diff" ? "Transforming..." : "Humanize & Diff"}
          </button>
          <button
            type="button"
            disabled={loading !== null}
            onClick={() => runAction("optimize")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#222A35] bg-[#161C24] px-3.5 py-1.5 text-xs font-medium text-[#38BDF8] hover:border-[#38BDF8]/50 disabled:opacity-50"
          >
            <Zap className="h-3.5 w-3.5" />
            {loading === "optimize" ? "Scanning..." : "Optimize"}
          </button>
          <button
            type="button"
            disabled={loading !== null}
            onClick={() => runAction("validate")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#222A35] bg-[#161C24] px-3.5 py-1.5 text-xs font-medium text-[#EEF2F6] hover:border-[#34D399]/50 disabled:opacity-50"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-[#34D399]" />
            {loading === "validate" ? "Validating..." : "Validate"}
          </button>

          <button
            type="button"
            onClick={copyTransformed}
            className="inline-flex items-center gap-1 rounded-lg border border-[#222A35] bg-[#090B0E] px-2.5 py-1.5 text-xs text-[#94A3B8] hover:text-[#EEF2F6]"
            title="Copy output"
          >
            <Copy className="h-3.5 w-3.5" />
            {copied ? "Copied" : "Copy"}
          </button>
          <button
            type="button"
            onClick={downloadOutput}
            className="inline-flex items-center gap-1 rounded-lg border border-[#222A35] bg-[#090B0E] px-2.5 py-1.5 text-xs text-[#94A3B8] hover:text-[#EEF2F6]"
            title="Download output"
          >
            <Download className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {error}
        </div>
      )}

      {/* Split Workspace */}
      <div className="grid flex-1 gap-4 lg:grid-cols-12 min-h-[600px]">
        {/* Left: Monaco Source Editor */}
        <div className="lg:col-span-6 flex flex-col overflow-hidden rounded-xl border border-[#222A35] bg-[#10141A]">
          <div className="flex items-center justify-between border-b border-[#222A35] px-4 py-2 text-xs text-[#94A3B8]">
            <div className="flex items-center gap-2">
              <FileCode2 className="h-3.5 w-3.5 text-[#34D399]" />
              <span className="font-medium text-[#EEF2F6]">Source Editor</span>
            </div>
            <span className="font-mono text-[11px] text-[#38BDF8]">
              {editorLang.toUpperCase()}
            </span>
          </div>
          <div className="flex-1 min-h-[520px]">
            <CodeEditor value={code} onChange={setCode} language={editorLang} />
          </div>
        </div>

        {/* Right: Intelligence / Diff / Optimize / Validate */}
        <div className="lg:col-span-6 flex flex-col overflow-hidden rounded-xl border border-[#222A35] bg-[#10141A]">
          <div className="flex items-center gap-1 border-b border-[#222A35] px-3 py-2 text-xs">
            {(
              [
                { id: "intelligence", label: "Intelligence" },
                { id: "diff", label: "Diff & Explanations" },
                { id: "optimize", label: "Optimizer" },
                { id: "validate", label: "Validation" },
              ] as const
            ).map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setActiveTab(t.id)}
                className={`rounded-md px-3 py-1 font-medium transition-colors ${
                  activeTab === t.id
                    ? "bg-[#161C24] text-[#34D399] border border-[#059669]/40"
                    : "text-[#94A3B8] hover:text-[#EEF2F6]"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs">
            {activeTab === "intelligence" && (
              <>
                {!analysis ? (
                  <div className="text-[#94A3B8]">
                    Click <strong className="text-[#EEF2F6]">Analyze</strong> to run AST/Tree-sitter
                    parsing, complexity metrics, dead-code checks, and heuristic AI-pattern review.
                  </div>
                ) : (
                  <div className="space-y-4">
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                      <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                        <div className="text-[#94A3B8]">Language</div>
                        <div className="mt-1 font-semibold text-[#34D399]">
                          {analysis.detected_language.toUpperCase()} (
                          {Math.round(analysis.detection_confidence * 100)}%)
                        </div>
                      </div>
                      <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                        <div className="text-[#94A3B8]">Functions</div>
                        <div className="mt-1 font-semibold text-[#EEF2F6]">
                          {analysis.structure.functions.length}
                        </div>
                      </div>
                      <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                        <div className="text-[#94A3B8]">Max Complexity</div>
                        <div className="mt-1 font-semibold text-[#38BDF8]">
                          {analysis.intelligence.max_cyclomatic_complexity}
                        </div>
                      </div>
                      <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                        <div className="text-[#94A3B8]">AI-Pattern Signal</div>
                        <div className="mt-1 font-semibold text-amber-300">
                          {analysis.ai_patterns.heuristic_indicator_level}
                        </div>
                      </div>
                    </div>

                    <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 text-[#94A3B8]">
                      {analysis.intelligence.maintainability_note}
                    </div>

                    {!analysis.structure.parse_success && (
                      <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-rose-300">
                        <div className="font-medium mb-1">Syntax Errors</div>
                        {analysis.structure.syntax_errors.map((e, i) => (
                          <div key={i}>
                            Line {e.line}:{e.column} — {e.message}
                          </div>
                        ))}
                      </div>
                    )}

                    <div>
                      <div className="mb-2 font-medium text-[#EEF2F6]">
                        Quality Findings ({analysis.intelligence.findings.length})
                      </div>
                      <div className="space-y-2">
                        {analysis.intelligence.findings.map((f, i) => (
                          <div
                            key={i}
                            className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3"
                          >
                            <div className="flex items-center justify-between">
                              <span className="font-medium text-[#EEF2F6]">{f.title}</span>
                              <span className="font-mono text-[11px] text-[#38BDF8]">
                                L{f.line} • {f.severity}
                              </span>
                            </div>
                            <p className="mt-1 text-[#94A3B8]">{f.detail}</p>
                            <p className="mt-1 text-[#34D399]">{f.recommendation}</p>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-3">
                      <div className="font-medium text-amber-300 mb-1">
                        Heuristic Pattern Observations
                      </div>
                      <p className="text-[11px] text-[#94A3B8] mb-2">
                        {analysis.ai_patterns.disclaimer}
                      </p>
                      <div className="space-y-1.5">
                        {analysis.ai_patterns.observations.map((o, i) => (
                          <div key={i} className="text-[#EEF2F6]">
                            <span className="font-mono text-[#38BDF8]">L{o.line}</span> [{o.confidence}]{" "}
                            {o.explanation}
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </>
            )}

            {activeTab === "diff" && (
              <>
                {!humanized ? (
                  <div className="text-[#94A3B8]">
                    Click <strong className="text-[#34D399]">Humanize & Diff</strong> to transform
                    the complete file and inspect the output editor or full-file diff.
                  </div>
                ) : (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-2">
                      <div className="flex items-center gap-2">
                        <span className="text-[#EEF2F6]">
                          Engine: <span className="font-mono text-[#34D399]">{humanized.engine_used}</span>
                        </span>
                        {humanized.completeness_verified && (
                          <span className="rounded bg-[#059669]/20 px-2 py-0.5 text-[10px] text-[#34D399]">
                            Complete File Verified
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[#94A3B8]">
                          +{humanized.diff.added_lines} / -{humanized.diff.removed_lines}
                        </span>
                        <div className="flex rounded-md border border-[#222A35] bg-[#10141A] p-0.5">
                          <button
                            type="button"
                            onClick={() => setDiffViewMode("output")}
                            className={`rounded px-2 py-0.5 text-[11px] ${
                              diffViewMode === "output"
                                ? "bg-[#059669] text-white"
                                : "text-[#94A3B8]"
                            }`}
                          >
                            Output Editor
                          </button>
                          <button
                            type="button"
                            onClick={() => setDiffViewMode("diff")}
                            className={`rounded px-2 py-0.5 text-[11px] ${
                              diffViewMode === "diff"
                                ? "bg-[#059669] text-white"
                                : "text-[#94A3B8]"
                            }`}
                          >
                            Full Diff
                          </button>
                        </div>
                      </div>
                    </div>
                    <div className="h-[340px] overflow-hidden rounded-lg border border-[#222A35]">
                      {diffViewMode === "output" ? (
                        <CodeEditor
                          value={humanized.transformed_code}
                          language={humanized.language}
                          readOnly
                        />
                      ) : (
                        <CodeDiffEditor
                          original={code}
                          modified={humanized.transformed_code}
                          language={humanized.language}
                        />
                      )}
                    </div>
                    <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 space-y-1.5">
                      <div className="font-medium text-[#EEF2F6]">Transformation Explanations</div>
                      {humanized.explanations.map((ex, i) => (
                        <div key={i} className="text-[#94A3B8]">
                          <span className="text-[#34D399]">[{ex.category}]</span> {ex.description}
                        </div>
                      ))}
                      <div className="pt-1 text-[11px] text-amber-300">
                        {humanized.semantic_equivalence_note}
                      </div>
                    </div>
                  </div>
                )}
              </>
            )}

            {activeTab === "optimize" && (
              <>
                {!optimized ? (
                  <div className="text-[#94A3B8]">
                    Click <strong className="text-[#38BDF8]">Optimize</strong> to scan for
                    bottlenecks, generate the complete optimized file, and validate it.
                  </div>
                ) : (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[#38BDF8]">{optimized.engine_used}</span>
                        {optimized.completeness_verified && (
                          <span className="rounded bg-[#059669]/20 px-2 py-0.5 text-[10px] text-[#34D399]">
                            Complete File Verified
                          </span>
                        )}
                      </div>
                      <div className="flex rounded-md border border-[#222A35] bg-[#10141A] p-0.5">
                        <button
                          type="button"
                          onClick={() => setOptViewMode("output")}
                          className={`rounded px-2 py-0.5 text-[11px] ${
                            optViewMode === "output"
                              ? "bg-[#059669] text-white"
                              : "text-[#94A3B8]"
                          }`}
                        >
                          Output Editor
                        </button>
                        <button
                          type="button"
                          onClick={() => setOptViewMode("diff")}
                          className={`rounded px-2 py-0.5 text-[11px] ${
                            optViewMode === "diff"
                              ? "bg-[#059669] text-white"
                              : "text-[#94A3B8]"
                          }`}
                        >
                          Full Diff
                        </button>
                      </div>
                    </div>

                    <div className="h-[300px] overflow-hidden rounded-lg border border-[#222A35]">
                      {optViewMode === "output" ? (
                        <CodeEditor
                          value={optimized.suggested_code}
                          language={optimized.language}
                          readOnly
                        />
                      ) : (
                        <CodeDiffEditor
                          original={code}
                          modified={optimized.suggested_code}
                          language={optimized.language}
                        />
                      )}
                    </div>

                    {optimized.validation && (
                      <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 flex flex-wrap items-center justify-between gap-2">
                        <span className="text-[#EEF2F6]">
                          Validation: <strong className="text-[#34D399]">{optimized.validation.compilation_status}</strong>
                        </span>
                        <span className="font-mono text-[#38BDF8]">
                          Behavior: {optimized.validation.behavioral_comparison}
                        </span>
                      </div>
                    )}

                    <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 text-[#EEF2F6]">
                      {optimized.theoretical_summary}
                      {optimized.explanations.length > 0 && (
                        <ul className="mt-2 space-y-1 text-[#94A3B8]">
                          {optimized.explanations.map((ex, i) => (
                            <li key={i}>• {ex}</li>
                          ))}
                        </ul>
                      )}
                      <div className="mt-1.5 text-[11px] text-amber-300">
                        {optimized.measurement_disclaimer}
                      </div>
                    </div>

                    {optimized.opportunities.map((op, i) => (
                      <div
                        key={i}
                        className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 space-y-1"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-[#EEF2F6]">{op.title}</span>
                          <span className="font-mono text-[#38BDF8]">L{op.line}</span>
                        </div>
                        <p className="text-[#94A3B8]">{op.detail}</p>
                        <p className="text-[#34D399]">Impact: {op.theoretical_impact}</p>
                        <p className="text-[#EEF2F6]">Suggestion: {op.suggestion}</p>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}

            {activeTab === "validate" && (
              <div className="space-y-3">
                <div>
                  <label className="block text-[#94A3B8] mb-1">
                    Optional Standard Input (stdin) for Differential Test
                  </label>
                  <textarea
                    value={stdinInput}
                    onChange={(e) => setStdinInput(e.target.value)}
                    rows={2}
                    placeholder="e.g. 42"
                    className="w-full rounded-lg border border-[#222A35] bg-[#090B0E] p-2 font-mono text-xs text-[#EEF2F6] outline-none focus:border-[#059669]"
                  />
                </div>
                {!validation ? (
                  <div className="text-[#94A3B8]">
                    Click <strong className="text-[#EEF2F6]">Validate</strong> to run syntax,
                    compilation, and isolated differential execution checks.
                  </div>
                ) : (
                  <div className="space-y-3">
                    <div className="grid grid-cols-2 gap-2.5">
                      <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                        <div className="text-[#94A3B8]">Syntax & Compile</div>
                        <div className="mt-1 flex items-center gap-1.5 font-medium text-[#EEF2F6]">
                          {validation.syntax_valid ? (
                            <CheckCircle2 className="h-4 w-4 text-[#34D399]" />
                          ) : (
                            <AlertTriangle className="h-4 w-4 text-rose-400" />
                          )}
                          {validation.compilation_status}
                        </div>
                      </div>
                      <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3">
                        <div className="text-[#94A3B8]">Behavioral Comparison</div>
                        <div className="mt-1 flex items-center gap-1.5 font-medium text-[#38BDF8]">
                          <GitCompare className="h-4 w-4" />
                          {validation.behavioral_comparison}
                        </div>
                      </div>
                    </div>

                    {validation.case_results.map((c, i) => (
                      <div
                        key={i}
                        className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 space-y-1"
                      >
                        <div className="flex justify-between font-medium">
                          <span>{c.name}</span>
                          <span className={c.matched ? "text-[#34D399]" : "text-rose-400"}>
                            {c.matched ? "MATCHED" : "MISMATCH"}
                          </span>
                        </div>
                        <div className="font-mono text-[11px] text-[#94A3B8]">
                          Original (exit {c.original_exit_code}): {c.original_stdout || "<empty>"}
                        </div>
                        <div className="font-mono text-[11px] text-[#94A3B8]">
                          Candidate (exit {c.transformed_exit_code}):{" "}
                          {c.transformed_stdout || "<empty>"}
                        </div>
                      </div>
                    ))}

                    <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 text-[11px] text-amber-200 space-y-1">
                      {validation.validation_limitations.map((lim, i) => (
                        <div key={i}>• {lim}</div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
