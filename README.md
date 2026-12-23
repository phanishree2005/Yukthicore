# YUKTICORE

**Think Smarter. Code Better.**  
*AI-Powered Code Intelligence, Transformation, Optimization & Compiler Analysis Platform*

---

## Overview

YUKTICORE is a production-oriented developer platform for analyzing, transforming, validating, benchmarking, and inspecting source code across Python, C++, and CUDA C++.

### Core Modules
1. **YUKTI Code Intelligence**: Language auto-detection, Python `ast` & Tree-sitter C++/CUDA parsing, cyclomatic complexity, nesting depth, duplication detection, dead-code identification, and maintainability observations.
2. **YUKTI Code Humanizer & Diff Engine**: Six transformation modes with deterministic AST/rule-based transformations and optional configurable LLM provider (`openai` / `gemini` / `anthropic`), paired with side-by-side Monaco Diff inspection.
3. **YUKTI AI Pattern Analyzer**: Heuristic stylistic indicator scanner (never claims proof of AI authorship).
4. **YUKTI Compiler Intelligence**: AST inspection, `g++ -fsyntax-only -Wall -Wextra` diagnostics, CPython `dis` bytecode, and LLVM IR via `clang++` (honestly reports unavailability when `clang++` is not installed).
5. **YUKTI Optimizer & Differential Validation**: Bottleneck detection plus isolated subprocess differential testing on identical inputs.
6. **YUKTI Benchmark Lab**: Multi-run `time.perf_counter_ns` and `tracemalloc` measurements with mean, median, standard deviation, and Recharts visualizations.
7. **YUKTI GPU Intelligence (NVIDIA Focus)**: Static CUDA C++ kernel extraction, launch configuration checks, global memory coalescing, shared-memory synchronization, warp divergence, and PCIe transfer analysis, plus real `nvcc`/`nvidia-smi`/`nsys`/`ncu` toolchain probing.

---

## Architecture

```mermaid
flowchart LR
    UI["Next.js + Monaco + Recharts"] --> API["FastAPI REST API (/api/v1)"]
    API --> PARSE["Parsers (Python AST, Tree-sitter C++)"]
    API --> INTEL["Code Intelligence & AI Pattern Heuristics"]
    API --> HUMAN["Humanizer (Deterministic + Optional LLM)"]
    API --> COMP["Compiler Engine (g++, dis, clang++ IR)"]
    API --> GPU["CUDA Static Analyzer & NVIDIA Probe"]
    API --> SANDBOX["Isolated Subprocess Sandbox (Validate & Benchmark)"]
    API --> DB["SQLAlchemy Async DB (SQLite / PostgreSQL)"]
```

---

## Verified Toolchain & Environment Support

- **Python**: Full support (`ast`, `dis`, isolated subprocess validation & benchmarking).
- **C++**: Full support when `g++` is installed (`tree-sitter-cpp`, `g++` diagnostics, compiled validation & benchmarking); LLVM IR requires `clang++`.
- **CUDA C++**: Static kernel/memory/divergence analysis works everywhere; compilation & profiling require NVIDIA GPU + CUDA Toolkit (`nvcc`, `nsys`, `ncu`).

---

## Quick Start (Local Development)

### 1. Backend (FastAPI)
```powershell
cd backend
uv venv .venv
uv pip install -r requirements.txt --python .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (Next.js)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Automated Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### 4. Docker Compose
```bash
docker compose up --build
```

---

## Security Model
- Untrusted user code is **never** executed inside the FastAPI process.
- Validation and benchmarking run in isolated temporary directories (`tempfile.TemporaryDirectory`) with restricted environment variables (no API keys or DB credentials passed) and strict execution timeouts (`SANDBOX_TIMEOUT_SECONDS`).
- Raw submitted source code is not persisted in the database history table; only operation summaries and metrics are stored.
