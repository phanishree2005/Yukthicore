"use client";

import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { HistoryItem } from "@/types/api";
import { History, Trash2 } from "lucide-react";

export default function HistoryPage() {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [filter, setFilter] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const load = async (kind: string) => {
    setLoading(true);
    try {
      const data = await api.historyList(kind || undefined);
      setItems(data);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(filter);
  }, [filter]);

  const remove = async (id: number) => {
    await api.historyDelete(id);
    setItems((prev) => prev.filter((x) => x.id !== id));
  };

  return (
    <div className="mx-auto flex w-full max-w-[1200px] flex-1 flex-col gap-4 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#222A35] bg-[#10141A] p-4">
        <div className="flex items-center gap-2.5">
          <History className="h-5 w-5 text-[#34D399]" />
          <div>
            <h1 className="text-sm font-semibold text-[#EEF2F6]">Project History</h1>
            <p className="text-xs text-[#94A3B8]">
              Metadata & summaries of past analyses, transformations, validations, and benchmarks
            </p>
          </div>
        </div>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="rounded-lg border border-[#222A35] bg-[#090B0E] px-3 py-1.5 text-xs text-[#EEF2F6]"
        >
          <option value="">All Categories</option>
          <option value="analyze">Analyze</option>
          <option value="humanize">Humanize</option>
          <option value="optimize">Optimize</option>
          <option value="validate">Validate</option>
          <option value="benchmark">Benchmark</option>
          <option value="gpu">GPU</option>
        </select>
      </div>

      {loading ? (
        <div className="text-xs text-[#94A3B8]">Loading history...</div>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-[#222A35] bg-[#10141A] p-8 text-center text-xs text-[#94A3B8]">
          No history records found.
        </div>
      ) : (
        <div className="space-y-2.5">
          {items.map((item) => (
            <div
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#222A35] bg-[#10141A] p-4 text-xs"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-[#059669]/20 px-2 py-0.5 font-mono text-[10px] text-[#34D399]">
                    {item.kind}
                  </span>
                  <span className="font-medium text-[#EEF2F6]">{item.title}</span>
                  <span className="font-mono text-[#38BDF8]">{item.language}</span>
                </div>
                <p className="text-[#94A3B8]">{item.summary}</p>
              </div>
              <div className="flex items-center gap-3">
                <span className="text-[11px] text-[#94A3B8]">
                  {new Date(item.created_at).toLocaleString()}
                </span>
                <button
                  type="button"
                  onClick={() => remove(item.id)}
                  className="rounded-md border border-[#222A35] p-1.5 text-[#94A3B8] hover:text-rose-400"
                  title="Delete record"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
