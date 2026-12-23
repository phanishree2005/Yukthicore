# YUKTICORE Architecture & Security

## Backend Architecture (`backend/app/`)
- `api/v1/`: Versioned REST endpoints (`health`, `languages`, `analyze`, `humanize`, `compare`, `explain`, `compiler`, `optimize`, `validate`, `benchmark`, `gpu`, `history`).
- `parsers/`: Language auto-detection and AST/CST parsers (`python.ast`, `tree-sitter-cpp`).
- `analyzers/`: Structural complexity, dead-code, duplication, and heuristic AI-pattern analysis.
- `humanizer/` & `ai_engine/`: Deterministic rule engine + configurable LLM provider (`openai`, `gemini`, `anthropic`) with retries and timeouts.
- `compiler_engine/`: AST serialization, `g++` diagnostics, CPython `dis` bytecode, and `clang++` LLVM IR emission.
- `validation/` & `benchmarking/`: Isolated subprocess execution with `tempfile.TemporaryDirectory`, stripped environment variables, and strict timeouts.
- `gpu_engine/`: Static CUDA C++ kernel, coalescing, divergence, and launch-configuration analyzer + NVIDIA toolchain probing.
- `database/` & `models/`: Async SQLAlchemy persistence (`sqlite+aiosqlite` default, `postgresql+asyncpg` supported).

## Security Controls
1. **Subprocess Isolation**: User code executes in short-lived temporary directories with `_restricted_env()` (stripping `LLM_API_KEY`, `DATABASE_URL`, etc.) and `subprocess.run(..., timeout=...)`.
2. **Input Bounds**: All endpoints enforce `max_length=100_000` on code payloads and bounded iteration counts (`1..20`) on benchmarks.
3. **Honest Reporting**: Missing compilers (`clang++`, `nvcc`, `nvidia-smi`) are reported via `detect_toolchains()` without fabricating IR or GPU telemetry.
