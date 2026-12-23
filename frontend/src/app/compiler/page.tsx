"use client";

import { useState } from "react";
import { CodeEditor } from "@/components/editor/CodeEditor";
import { api } from "@/services/api";
import type { CompilerAnalysisResponse, IRResponse } from "@/types/api";
import { Cpu, Play, TerminalSquare } from "lucide-react";

const SAMPLE_CPP = `#include <iostream>
#include <vector>

int sum_squares(const std::vector<int>& values) {
    int total = 0;
    for (int v : values) {
        total += v * v;
    }
    return total;
}

int main() {
    std::vector<int> nums = {1, 2, 3, 4};
    std::cout << sum_squares(nums) << '\\n';
    return 0;
}
`;

export default function CompilerExplorerPage() {
  const [code, setCode] = useState(SAMPLE_CPP);
  const [language, setLanguage] = useState("cpp");
  const [optLevel, setOptLevel] = useState("-O2");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<CompilerAnalysisResponse | null>(null);
  const [ir, setIr] = useState<IRResponse | null>(null);
  const [tab, setTab] = useState<"ast" | "ir" | "diagnostics">("ast");

  const runCompiler = async () => {
    setLoading(true);
    setError(null);
    try {
      const [aRes, irRes] = await Promise.all([
        api.compilerAnalyze(code, language),
        api.compilerIR(code, language, optLevel),
      ]);
      setAnalysis(aRes);
      setIr(irRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Compiler request failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col gap-4 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#222A35] bg-[#10141A] p-4">
        <div className="flex items-center gap-2.5">
          <TerminalSquare className="h-5 w-5 text-[#38BDF8]" />
          <div>
            <h1 className="text-sm font-semibold text-[#EEF2F6]">Compiler Explorer</h1>
            <p className="text-xs text-[#94A3B8]">
              AST inspection, g++ diagnostics, CPython bytecode, and LLVM IR (when Clang is installed)
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 text-xs text-[#EEF2F6]"
          >
            <option value="cpp">C++</option>
            <option value="c">C</option>
            <option value="python">Python</option>
            <option value="cuda">CUDA C++</option>
          </select>

          <select
            value={optLevel}
            onChange={(e) => setOptLevel(e.target.value)}
            className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 text-xs text-[#EEF2F6]"
          >
            <option value="-O0">-O0</option>
            <option value="-O1">-O1</option>
            <option value="-O2">-O2</option>
            <option value="-O3">-O3</option>
          </select>

          <button
            type="button"
            disabled={loading}
            onClick={runCompiler}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#059669] px-4 py-1.5 text-xs font-medium text-white hover:bg-[#047857] disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {loading ? "Inspecting..." : "Compile & Inspect"}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="grid flex-1 gap-4 lg:grid-cols-12 min-h-[580px]">
        <div className="lg:col-span-6 overflow-hidden rounded-xl border border-[#222A35] bg-[#10141A] flex flex-col">
          <div className="border-b border-[#222A35] px-4 py-2 text-xs text-[#94A3B8]">
            Source Code ({language.toUpperCase()})
          </div>
          <div className="flex-1 min-h-[500px]">
            <CodeEditor value={code} onChange={setCode} language={language} />
          </div>
        </div>

        <div className="lg:col-span-6 overflow-hidden rounded-xl border border-[#222A35] bg-[#10141A] flex flex-col">
          <div className="flex items-center justify-between border-b border-[#222A35] px-3 py-2 text-xs">
            <div className="flex gap-1">
              {(
                [
                  { id: "ast", label: "AST" },
                  { id: "ir", label: "Intermediate Representation" },
                  { id: "diagnostics", label: "Diagnostics & Toolchain" },
                ] as const
              ).map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  className={`rounded-md px-3 py-1 font-medium ${
                    tab === t.id
                      ? "bg-[#161C24] text-[#34D399] border border-[#059669]/40"
                      : "text-[#94A3B8] hover:text-[#EEF2F6]"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
            {analysis && (
              <span className="font-mono text-[11px] text-[#38BDF8]">
                {analysis.parser_used}
              </span>
            )}
          </div>

          <div className="flex-1 overflow-y-auto p-4 text-xs">
            {!analysis ? (
              <div className="text-[#94A3B8]">
                Click <strong className="text-[#EEF2F6]">Compile & Inspect</strong> to generate the
                AST, compiler diagnostics, and intermediate representation.
              </div>
            ) : tab === "ast" ? (
              <pre className="whitespace-pre-wrap font-mono text-[11px] text-[#CBD5E1] bg-[#090B0E] p-3 rounded-lg border border-[#222A35] overflow-x-auto">
                {analysis.ast_tree
                  ? JSON.stringify(analysis.ast_tree, null, 2)
                  : analysis.ast_text}
              </pre>
            ) : tab === "ir" ? (
              <div className="space-y-3">
                {ir?.available ? (
                  <>
                    <div className="flex items-center justify-between text-[#34D399]">
                      <span>{ir.ir_kind}</span>
                      <span className="font-mono text-[11px] text-[#94A3B8]">
                        {ir.toolchain_used}
                      </span>
                    </div>
                    <pre className="whitespace-pre-wrap font-mono text-[11px] text-[#CBD5E1] bg-[#090B0E] p-3 rounded-lg border border-[#222A35] overflow-x-auto">
                      {ir.ir_text}
                    </pre>
                  </>
                ) : (
                  <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-4 text-amber-200 space-y-2">
                    <div className="font-semibold">IR Unavailable in Current Environment</div>
                    <p>{ir?.unavailable_reason}</p>
                    {ir?.diagnostics && ir.diagnostics.length > 0 && (
                      <pre className="mt-2 font-mono text-[11px] text-rose-300">
                        {ir.diagnostics.join("\n")}
                      </pre>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                <div>
                  <div className="font-medium text-[#EEF2F6] mb-2">
                    Compiler Diagnostics ({analysis.diagnostics.length})
                  </div>
                  {analysis.diagnostics.length === 0 ? (
                    <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 text-[#34D399]">
                      Zero compiler errors or warnings reported.
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {analysis.diagnostics.map((d, i) => (
                        <div
                          key={i}
                          className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3"
                        >
                          <span className="font-mono text-[#38BDF8]">
                            L{d.line}:{d.column} [{d.severity}] ({d.source})
                          </span>{" "}
                          — {d.message}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div>
                  <div className="font-medium text-[#EEF2F6] mb-2">Toolchain Availability</div>
                  <div className="grid grid-cols-2 gap-2">
                    {Object.entries(analysis.toolchain_status).map(([name, info]) => (
                      <div
                        key={name}
                        className="rounded-lg border border-[#222A35] bg-[#090B0E] p-2.5 flex items-center justify-between"
                      >
                        <span className="font-mono text-[#EEF2F6]">{name}</span>
                        <span
                          className={
                            info.available ? "text-[#34D399]" : "text-[#94A3B8]"
                          }
                        >
                          {info.available ? "Available" : "Not Installed"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3 space-y-1">
                  <div className="flex items-center gap-1.5 font-medium text-[#EEF2F6]">
                    <Cpu className="h-3.5 w-3.5 text-[#34D399]" />
                    Observations
                  </div>
                  {analysis.optimization_observations.map((obs, i) => (
                    <div key={i} className="text-[#94A3B8]">
                      • {obs}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
