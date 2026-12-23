"use client";

import dynamic from "next/dynamic";

const MonacoEditor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => (
    <div className="flex h-full items-center justify-center bg-[#0D1117] text-xs text-[#94A3B8]">
      Loading Monaco Editor...
    </div>
  ),
});

const MonacoDiffEditor = dynamic(
  () => import("@monaco-editor/react").then((m) => m.DiffEditor),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-full items-center justify-center bg-[#0D1117] text-xs text-[#94A3B8]">
        Loading Diff Editor...
      </div>
    ),
  }
);

function mapMonacoLanguage(lang: string): string {
  switch (lang) {
    case "cuda":
    case "cpp":
    case "c":
      return "cpp";
    case "typescript":
      return "typescript";
    case "javascript":
      return "javascript";
    default:
      return "python";
  }
}

export function CodeEditor({
  value,
  onChange,
  language = "python",
  height = "100%",
  readOnly = false,
}: {
  value: string;
  onChange?: (val: string) => void;
  language?: string;
  height?: string;
  readOnly?: boolean;
}) {
  return (
    <MonacoEditor
      height={height}
      language={mapMonacoLanguage(language)}
      value={value}
      theme="vs-dark"
      onChange={(v) => onChange?.(v ?? "")}
      options={{
        readOnly,
        minimap: { enabled: false },
        fontSize: 13,
        fontFamily: "var(--font-geist-mono), Consolas, monospace",
        scrollBeyondLastLine: false,
        automaticLayout: true,
        padding: { top: 12, bottom: 12 },
      }}
    />
  );
}

export function CodeDiffEditor({
  original,
  modified,
  language = "python",
  height = "100%",
}: {
  original: string;
  modified: string;
  language?: string;
  height?: string;
}) {
  return (
    <MonacoDiffEditor
      height={height}
      language={mapMonacoLanguage(language)}
      original={original}
      modified={modified}
      theme="vs-dark"
      options={{
        readOnly: true,
        renderSideBySide: true,
        minimap: { enabled: false },
        fontSize: 13,
        fontFamily: "var(--font-geist-mono), Consolas, monospace",
        scrollBeyondLastLine: false,
        automaticLayout: true,
      }}
    />
  );
}
