<div align="center">

# YUKTICORE

**Think Smarter. Code Better.**

*AI-Powered Code Intelligence, Transformation, Optimization, Differential Validation & Compiler/GPU Analysis Platform*

[![Python](https://img.shields.io/badge/Python-3.14-059669?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-059669?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-16-090B0E?style=flat-square&logo=nextdotjs&logoColor=34D399)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-38BDF8?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-38BDF8?style=flat-square&logo=docker&logoColor=white)](https://www.docker.com/)
[![YUKTICORE CI](https://github.com/phanishree2005/Yukthicore/actions/workflows/ci.yml/badge.svg)](https://github.com/phanishree2005/Yukthicore/actions/workflows/ci.yml)

</div>

---

## 1. Project Overview

**YUKTICORE** (*Yukti* = reasoning, logic, intelligence; *Core* = fundamental computational engine) is a production-oriented engineering platform that analyzes, transforms, compiles, differentially validates, and benchmarks source code across **Python**, **C++**, and **CUDA C++**.

Unlike generic LLM wrappers that emit unverified code snippets, YUKTICORE pairs language-aware parsers (**Python AST**, **Tree-sitter C++**), real compiler toolchains (**`g++`**, **`clang++`**, **CPython `dis`**), **complete-file verification**, **isolated subprocess differential testing**, and **multi-run empirical benchmarking** into one unified developer workspace.

---

## 2. Problem Statement

Modern AI-assisted coding workflows suffer from four recurring engineering failures:
1. **Partial & Truncated Outputs**: Transformations often return snippets, `...` placeholders, or omit imports and entry points.
2. **Unverified Behavioral Changes**: Refactored or "optimized" code frequently breaks edge cases or alters outputs silently.
3. **Fabricated Metrics**: Many tools invent complexity speedups, compiler IR, or GPU occupancy numbers without executing or measuring anything.
4. **Unsafe Code Execution**: Running untrusted user code inside web server processes risks credential leakage and host instability.

YUKTICORE solves these by enforcing **completeness verification**, **isolated differential testing**, **measured-only benchmarking**, and **honest toolchain reporting**.

---

## 3. Screenshots

### Landing Page
![YUKTICORE Landing Page](docs/screenshots/landing.png)

### IDE Workspace (Monaco Editor, Code Intelligence, Humanizer & Validation)
![YUKTICORE Workspace](docs/screenshots/workspace.png)

### Compiler Explorer & NVIDIA GPU Intelligence
| Compiler Explorer | NVIDIA GPU Intelligence |
|---|---|
| ![Compiler Explorer](docs/screenshots/compiler.png) | ![GPU Intelligence](docs/screenshots/gpu.png) |

### Benchmark Lab
![Benchmark Lab](docs/screenshots/benchmarks.png)

---

## 4. Core Modules & Capabilities

| Module | Purpose | Key Techniques |
|---|---|---|
| **YUKTI Code Intelligence** | Structural & quality diagnostics | Language auto-detection, Python `ast` & `tree-sitter-cpp`, cyclomatic complexity, nesting depth, AST/n-gram duplication, unreachable/unused dead-code checks |
| **YUKTI Code Humanizer** | Readability & maintainability rewrites | 6 modes (`clean_readable`, `professional`, `beginner_friendly`, `idiomatic`, `maintainability`, `simplified`), structured JSON LLM mode (Groq / Gemini) + deterministic offline AST engine |
| **YUKTI AI Pattern Analyzer** | Heuristic stylistic review | Flags generic identifiers, narrating comments, and repetitive comment openers (**explicitly heuristic — never claims proof of authorship**) |
| **YUKTI Compiler Intelligence** | Compiler & IR inspection | Python AST + `dis` bytecode, Tree-sitter C++ CST, `g++ -fsyntax-only -Wall -Wextra` diagnostics, `clang++ -S -emit-llvm` IR (honest availability status when absent) |
| **YUKTI Optimizer & Validation** | Bottleneck detection & equivalence checks | Algorithmic/allocation/I/O scans + isolated differential execution comparing original and transformed stdout & exit codes on identical inputs |
| **YUKTI Benchmark Lab** | Empirical performance measurement | Multi-run `time.perf_counter_ns()` + `tracemalloc` (Python) and compiled `g++ -O0/-O1/-O2/-O3` runs (C++) with mean, median, min, max, stddev & Recharts plots |
| **YUKTI GPU Intelligence** | NVIDIA CUDA C++ static & toolchain analysis | `__global__`/`__device__` kernel extraction, `<<<grid, block>>>` checks, global memory coalescing, `__shared__` + `__syncthreads()` divergence, PCIe `cudaMemcpy` loop checks, `nvcc`/`nvidia-smi`/`nsys`/`ncu` probing |
| **YUKTI Diff & History** | Side-by-side comparison & audit trail | Monaco `DiffEditor`, unified diff stats, async SQLAlchemy persistence (metadata & metrics only; raw source code is not retained) |

---

## 4. System Architecture

```mermaid
flowchart LR
    UI["Next.js 16 + Monaco Editor + Recharts"] -->|REST /api/v1| API["FastAPI Backend"]
    API --> DET["Language Detector & Parsers (Python AST / Tree-sitter C++)"]
    API --> INTEL["Code Intelligence & Heuristic AI Pattern Analyzer"]
    API --> LLM["Multi-Provider LLM Engine (Groq / Gemini / Deterministic)"]
    LLM --> COMP_CHK["Completeness & Truncation Verifier"]
    API --> COMP["Compiler Engine (g++, dis, clang++ LLVM IR)"]
    API --> GPU["CUDA Static Analyzer & NVIDIA Toolchain Probe"]
    API --> SANDBOX["Isolated Subprocess Sandbox (Validate & Benchmark)"]
    API --> DB["Async SQLAlchemy (SQLite / PostgreSQL)"]
```

---

## 5. Technology Stack

- **Frontend**: Next.js 16 (App Router, Turbopack), React, TypeScript, Tailwind CSS, `@monaco-editor/react`, `lucide-react`, `recharts`
- **Backend**: Python 3.14, FastAPI, Pydantic v2, `pydantic-settings`, `httpx`, SQLAlchemy (Async), `aiosqlite` / PostgreSQL
- **Parsers & Compilers**: Python `ast` & `dis`, `tree-sitter`, `tree-sitter-python`, `tree-sitter-cpp`, `g++` (MinGW-W64 / GCC), `clang++` (optional)
- **Testing**: `pytest`, `pytest-asyncio`, `hypothesis` (property-based testing)
- **Infrastructure**: Docker, Docker Compose, Nginx reverse proxy

---

## 6. Folder Structure

```text
yukticore/
├── frontend/
│   └── src/
│       ├── app/                 # /, /workspace, /compiler, /gpu, /benchmarks, /dashboard, /history, /settings
│       ├── components/          # Monaco CodeEditor/DiffEditor, Navbar, YuktiLogo
│       ├── services/            # Typed FastAPI REST client
│       └── types/               # TypeScript API contracts
├── backend/
│   ├── app/
│   │   ├── api/v1/              # analyze, humanize, compiler, optimize_validate, benchmark, gpu, history, settings, health, languages
│   │   ├── ai_engine/           # Groq, Gemini, OpenAI, Anthropic & runtime provider switching
│   │   ├── analyzers/           # Code Intelligence & Heuristic AI Pattern Analyzer
│   │   ├── compiler_engine/     # AST, g++ diagnostics, dis bytecode, clang++ LLVM IR
│   │   ├── gpu_engine/          # CUDA C++ static analyzer & NVIDIA toolchain probe
│   │   ├── humanizer/           # Deterministic AST cleanup & unified diff
│   │   ├── optimizer/           # Algorithmic & allocation bottleneck scanner
│   │   ├── parsers/             # Language detector, Python AST, Tree-sitter C++
│   │   ├── validation/          # Completeness verifier & isolated subprocess sandbox
│   │   ├── benchmarking/        # Multi-run timing & memory harness
│   │   ├── database/ & models/  # Async SQLAlchemy engine & ActivityRecord
│   │   └── core/                # Settings & toolchain availability probing
│   ├── tests/                   # 21 automated pytest & Hypothesis tests
│   └── requirements.txt
├── infrastructure/
│   ├── docker/                  # backend.Dockerfile, frontend.Dockerfile
│   └── nginx/                   # nginx.conf reverse proxy
├── docs/
│   ├── ARCHITECTURE.md
│   └── DEVELOPMENT_LOG.md
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## 7. Quick Start (Local Development)

### Prerequisites
- **Python 3.11+** (verified on Python 3.14.0) and `uv` (or `pip`)
- **Node.js 20+** (verified on Node.js v22.21.0)
- **Optional Compilers**: `g++` (for C++ compilation/benchmarking), `clang++` (for LLVM IR), NVIDIA CUDA Toolkit `nvcc`/`nsys`/`ncu` (for GPU compilation/profiling)

### Environment Configuration
Copy `.env.example` to `backend/.env` and optionally configure your LLM provider keys:
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_key_here
GEMINI_API_KEY=your_gemini_key_here
```
> Without any API key, YUKTICORE runs cleanly using its deterministic AST/rule-based engine (`LLM_PROVIDER=none`).

### Start Backend (FastAPI)
```powershell
cd backend
uv venv .venv
uv pip install -r requirements.txt --python .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs`.

### Start Frontend (Next.js)
```powershell
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3000`** in your browser.

### Docker Compose (Full Stack + Nginx)
```bash
docker compose up --build
```

---

## 8. REST API Reference (`/api/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Service health, host metadata, real toolchain & LLM availability |
| `GET` | `/api/v1/languages` | Language adapters with explicit capability matrix |
| `POST` | `/api/v1/analyze` | Language detection, AST/Tree-sitter structure, quality findings & AI-pattern heuristics |
| `POST` | `/api/v1/humanize` | Complete-file transformation with completeness verification & unified diff |
| `POST` | `/api/v1/explain` | AST-grounded structural summary enriched by active LLM |
| `POST` | `/api/v1/compare` | Structured diff & line change counts |
| `POST` | `/api/v1/compiler/analyze` | AST tree, `g++` diagnostics & toolchain status |
| `POST` | `/api/v1/compiler/ir` | CPython `dis` bytecode or `clang++` LLVM IR (when installed) |
| `POST` | `/api/v1/optimize` | Bottleneck scan, complete optimized file & automatic differential validation |
| `POST` | `/api/v1/validate` | Isolated differential execution on identical `stdin` test cases |
| `POST` | `/api/v1/benchmark/run` | Multi-run timing & memory benchmark comparing original vs optimized code |
| `POST` | `/api/v1/gpu/analyze` | CUDA C++ kernel, coalescing, divergence & transfer analysis |
| `GET/POST/DELETE` | `/api/v1/history` | Recorded operation metadata & summaries |
| `GET/POST` | `/api/v1/settings/llm` | Inspect and switch active LLM provider (`groq`, `gemini`, `none`) at runtime |
| `POST` | `/api/v1/settings/llm/test` | Live connectivity & latency probe for configured LLM providers |

---

## 9. Testing & Verification

Run the full backend test suite (includes AST parsing, completeness rejection, 100+ line multi-class humanization/optimization, Hypothesis property-based diff tests, `g++` C++ validation, real Python benchmarking, CUDA static analysis, and live Groq + Gemini provider tests):
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Verify frontend unit tests, TypeScript compilation, and Next.js production build:
```powershell
cd frontend
npm test
npm run build
```

---

## 10. Security Model & Limitations

- **Subprocess & Container Isolation**: Untrusted user code is never executed inside the FastAPI process. Validation and benchmarking run inside short-lived `tempfile.TemporaryDirectory` sandboxes with stripped environment variables (`_restricted_env()`) and strict execution timeouts (`SANDBOX_TIMEOUT_SECONDS`). Setting `SANDBOX_ALLOW_DOCKER=true` runs code inside ephemeral hardened Docker containers (`--network none --read-only --pids-limit 64 --memory 256m --cpus 0.5`).
- **Secret Protection**: API keys remain exclusively in `backend/.env` and are never returned by any API endpoint or stored in the browser.
- **No Retained Source Code**: The database history table persists only operation metadata, summaries, and numeric metrics.
- **Honest Environment Limitations**:
  - When `clang++` is absent from `PATH`, LLVM IR emission reports unavailability instead of synthesizing IR.
  - When NVIDIA GPUs or `nvcc`/`nsys`/`ncu` are absent, GPU Intelligence performs static CUDA C++ analysis only and never fabricates occupancy or kernel timing.
  - Differential validation verifies behavioral equivalence only on the tested finite inputs; syntax/compilation success never guarantees full semantic equivalence.

---

## 11. Contributing

1. Fork the repository and create a feature branch.
2. Add or update `pytest` coverage in `backend/tests/` for any new analyzer, adapter, or endpoint.
3. Verify `pytest -v` and `npm run build` pass before opening a pull request.
