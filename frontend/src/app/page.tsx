import Link from "next/link";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Code2,
  Cpu,
  Gauge,
  GitCompare,
  ShieldCheck,
  TerminalSquare,
  Zap,
} from "lucide-react";

const FEATURES = [
  {
    icon: Code2,
    title: "Code Intelligence",
    desc: "Language-aware AST & Tree-sitter parsing, cyclomatic complexity, duplication, and dead-code diagnostics.",
  },
  {
    icon: GitCompare,
    title: "Humanizer & Diff Engine",
    desc: "Six transformation modes with explainable edits, syntax verification, and side-by-side Monaco diffs.",
  },
  {
    icon: TerminalSquare,
    title: "Compiler Intelligence",
    desc: "Inspect Python AST/bytecode, Tree-sitter C++ syntax trees, g++ diagnostics, and LLVM IR where supported.",
  },
  {
    icon: Zap,
    title: "Optimizer & Differential Validation",
    desc: "Isolated subprocess execution comparing original and transformed outputs on identical test inputs.",
  },
  {
    icon: Cpu,
    title: "NVIDIA GPU Intelligence",
    desc: "CUDA C++ kernel extraction, memory coalescing, shared-memory, warp divergence, and launch-config analysis.",
  },
  {
    icon: Gauge,
    title: "Benchmark Lab",
    desc: "Real multi-run timing and memory measurements with mean, median, standard deviation, and Recharts plots.",
  },
];

const LANGUAGES = [
  { name: "Python", status: "Full (AST, Bytecode, Sandbox, Bench)" },
  { name: "C++", status: "Full (Tree-sitter, g++, Sandbox, Bench)" },
  { name: "CUDA C++", status: "Static Kernel & Memory Analysis" },
  { name: "C", status: "Tree-sitter & Compiler Diagnostics" },
  { name: "TypeScript / JS", status: "Heuristic Analysis & Humanization" },
  { name: "Go / Rust / Java", status: "Language Detection (Adapters Planned)" },
];

export default function LandingPage() {
  return (
    <div className="flex flex-col">
      {/* Hero */}
      <section className="border-b border-[#222A35] bg-[#090B0E]">
        <div className="mx-auto max-w-[1200px] px-6 py-20 lg:py-24">
          <div className="inline-flex items-center gap-2 rounded-full border border-[#059669]/40 bg-[#059669]/10 px-3 py-1 text-xs font-medium text-[#34D399]">
            <Activity className="h-3.5 w-3.5" />
            <span>AI-Powered Code Intelligence, Compiler & GPU Engineering Platform</span>
          </div>

          <h1 className="mt-6 max-w-3xl text-3xl font-semibold tracking-tight text-[#EEF2F6] sm:text-5xl leading-tight">
            Understand Code. Transform Intelligence. Engineer Better Software.
          </h1>

          <p className="mt-5 max-w-2xl text-base text-[#94A3B8] leading-relaxed">
            YUKTICORE brings AI-powered code intelligence, compiler analysis, optimization,
            differential validation, and GPU-aware engineering into one intelligent developer
            workspace.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link
              href="/workspace"
              className="inline-flex items-center gap-2 rounded-lg bg-[#059669] px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-[#047857]"
            >
              Open Workspace
              <ArrowRight className="h-4 w-4" />
            </Link>
            <a
              href="#capabilities"
              className="inline-flex items-center gap-2 rounded-lg border border-[#222A35] bg-[#10141A] px-5 py-2.5 text-sm font-medium text-[#EEF2F6] transition-colors hover:border-[#34D399]/50 hover:bg-[#161C24]"
            >
              Explore Capabilities
            </a>
          </div>

          {/* Interactive Product Preview */}
          <div className="mt-14 rounded-xl border border-[#222A35] bg-[#10141A] p-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#222A35] pb-3 text-xs text-[#94A3B8]">
              <div className="flex items-center gap-2 font-mono">
                <span className="h-2.5 w-2.5 rounded-full bg-[#34D399]" />
                <span>yukticore-engine — pipeline preview</span>
              </div>
              <span className="text-[#38BDF8]">AST • Differential Validation • CUDA</span>
            </div>
            <div className="mt-4 grid gap-4 md:grid-cols-3 text-xs font-mono">
              <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3.5">
                <div className="text-[#34D399] mb-1.5">1. Parse & Analyze</div>
                <pre className="text-[#94A3B8] overflow-x-auto">{`def compute(items):
  # Loop through items
  for i in range(len(items)):
    ...`}</pre>
                <div className="mt-2 text-[11px] text-amber-400">
                  Finding: Nested loop + redundant comment
                </div>
              </div>
              <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3.5">
                <div className="text-[#38BDF8] mb-1.5">2. Validate & Compare</div>
                <div className="space-y-1 text-[#94A3B8]">
                  <div>Syntax: <span className="text-[#34D399]">PASSED</span></div>
                  <div>Compile: <span className="text-[#34D399]">PASSED</span></div>
                  <div>Differential: <span className="text-[#34D399]">MATCHED (3/3)</span></div>
                </div>
              </div>
              <div className="rounded-lg border border-[#222A35] bg-[#090B0E] p-3.5">
                <div className="text-[#34D399] mb-1.5">3. Measure Performance</div>
                <div className="space-y-1 text-[#94A3B8]">
                  <div>Original Mean: 1.84 ms</div>
                  <div>Optimized Mean: 0.42 ms</div>
                  <div className="text-[#34D399]">Measured Speedup: 4.38x</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Core Features */}
      <section id="capabilities" className="border-b border-[#222A35] bg-[#0D1015]">
        <div className="mx-auto max-w-[1200px] px-6 py-16">
          <h2 className="text-2xl font-semibold text-[#EEF2F6]">
            Built for Real Systems, Compiler & GPU Engineering
          </h2>
          <p className="mt-2 max-w-2xl text-sm text-[#94A3B8]">
            Every metric is grounded in real parsers, compilers, isolated execution sandboxes, and
            honest hardware availability checks.
          </p>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="rounded-xl border border-[#222A35] bg-[#10141A] p-5 transition-colors hover:border-[#059669]/50"
                >
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#059669]/15 text-[#34D399]">
                    <Icon className="h-4 w-4" />
                  </div>
                  <h3 className="mt-4 text-base font-medium text-[#EEF2F6]">{f.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-[#94A3B8]">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Supported Languages & Trust */}
      <section className="border-b border-[#222A35] bg-[#090B0E]">
        <div className="mx-auto max-w-[1200px] px-6 py-16 grid gap-10 lg:grid-cols-2">
          <div>
            <h2 className="text-xl font-semibold text-[#EEF2F6]">
              Modular Language Adapters
            </h2>
            <p className="mt-2 text-sm text-[#94A3B8]">
              Each adapter explicitly declares supported capabilities without overclaiming.
            </p>
            <div className="mt-6 space-y-2.5">
              {LANGUAGES.map((l) => (
                <div
                  key={l.name}
                  className="flex items-center justify-between rounded-lg border border-[#222A35] bg-[#10141A] px-4 py-2.5 text-xs"
                >
                  <span className="font-medium text-[#EEF2F6]">{l.name}</span>
                  <span className="text-[#94A3B8]">{l.status}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-[#222A35] bg-[#10141A] p-6">
            <div className="flex items-center gap-2 text-[#34D399] text-sm font-medium">
              <ShieldCheck className="h-4 w-4" />
              <span>Engineering & Security Guarantees</span>
            </div>
            <ul className="mt-4 space-y-3 text-xs text-[#94A3B8]">
              <li className="flex items-start gap-2">
                <CheckCircle2 className="h-4 w-4 text-[#34D399] shrink-0 mt-0.5" />
                <span>
                  Untrusted code runs only in isolated temporary directories with restricted
                  environments and strict timeouts — never inside the FastAPI process.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="h-4 w-4 text-[#34D399] shrink-0 mt-0.5" />
                <span>
                  AI-pattern analysis is strictly heuristic and never claims proof of authorship.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="h-4 w-4 text-[#34D399] shrink-0 mt-0.5" />
                <span>
                  Compiler IR and GPU profiling report real toolchain availability rather than
                  fabricating output.
                </span>
              </li>
            </ul>

            <div className="mt-6 flex flex-wrap gap-3">
              <Link
                href="/compiler"
                className="rounded-lg border border-[#222A35] bg-[#161C24] px-3.5 py-2 text-xs font-medium text-[#EEF2F6] hover:border-[#38BDF8]/50"
              >
                Compiler Explorer
              </Link>
              <Link
                href="/gpu"
                className="rounded-lg border border-[#222A35] bg-[#161C24] px-3.5 py-2 text-xs font-medium text-[#EEF2F6] hover:border-[#34D399]/50"
              >
                GPU Intelligence
              </Link>
              <Link
                href="/benchmarks"
                className="rounded-lg border border-[#222A35] bg-[#161C24] px-3.5 py-2 text-xs font-medium text-[#EEF2F6] hover:border-[#059669]/50"
              >
                Benchmark Lab
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-[#090B0E] py-8">
        <div className="mx-auto flex max-w-[1200px] flex-col sm:flex-row items-center justify-between gap-4 px-6 text-xs text-[#94A3B8]">
          <span>YUKTICORE — Think Smarter. Code Better.</span>
          <span>Code Intelligence • Compiler Analysis • Optimization • NVIDIA GPU Engineering</span>
        </div>
      </footer>
    </div>
  );
}
