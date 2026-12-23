import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from app.core.config import get_settings
from app.core.toolchains import detect_toolchains, get_environment_metadata
from app.validation.sandbox import _restricted_env


class VariantBenchmarkResult(BaseModel):
    label: str
    success: bool
    error: Optional[str] = None
    iterations: int = 0
    runs_ms: List[float] = Field(default_factory=list)
    mean_ms: Optional[float] = None
    median_ms: Optional[float] = None
    min_ms: Optional[float] = None
    max_ms: Optional[float] = None
    stddev_ms: Optional[float] = None
    peak_memory_kb: Optional[float] = None


class BenchmarkResponse(BaseModel):
    language: str
    compiler_version: str
    compiler_flags: str
    environment: Dict[str, str]
    is_sample_data: bool = False
    original: VariantBenchmarkResult
    optimized: Optional[VariantBenchmarkResult] = None
    speedup_factor: Optional[float] = None
    notes: List[str] = Field(default_factory=list)


def _benchmark_python(code: str, label: str, iterations: int, stdin_data: str) -> VariantBenchmarkResult:
    settings = get_settings()
    harness = (
        "import json, time, tracemalloc, sys, io\n"
        "_orig_stdin = sys.stdin\n"
        "with open('user_code.py', 'r', encoding='utf-8') as _f:\n"
        "    _src = _f.read()\n"
        "_compiled = compile(_src, 'user_code.py', 'exec')\n"
        "tracemalloc.start()\n"
        "sys.stdin = io.StringIO(" + json.dumps(stdin_data) + ")\n"
        "_t0 = time.perf_counter_ns()\n"
        "exec(_compiled, {'__name__': '__main__'})\n"
        "_t1 = time.perf_counter_ns()\n"
        "_, _peak = tracemalloc.get_traced_memory()\n"
        "tracemalloc.stop()\n"
        "print('__YUKTI_BENCH__' + json.dumps({'ms': (_t1 - _t0) / 1e6, 'peak_kb': _peak / 1024.0}))\n"
    )

    runs_ms: List[float] = []
    peaks_kb: List[float] = []

    with tempfile.TemporaryDirectory(prefix="yukti_bench_py_") as tmpdir:
        with open(os.path.join(tmpdir, "user_code.py"), "w", encoding="utf-8") as f:
            f.write(code)
        harness_path = os.path.join(tmpdir, "harness.py")
        with open(harness_path, "w", encoding="utf-8") as f:
            f.write(harness)

        for _ in range(iterations):
            try:
                proc = subprocess.run(
                    [sys.executable, "-I", harness_path],
                    capture_output=True,
                    text=True,
                    timeout=settings.sandbox_timeout_seconds,
                    cwd=tmpdir,
                    env=_restricted_env(),
                )
                if proc.returncode != 0:
                    return VariantBenchmarkResult(
                        label=label,
                        success=False,
                        error=(proc.stderr or f"Exited with code {proc.returncode}")[:1000],
                    )
                marker = "__YUKTI_BENCH__"
                found = None
                for line in reversed(proc.stdout.splitlines()):
                    if line.startswith(marker):
                        found = json.loads(line[len(marker) :])
                        break
                if not found:
                    return VariantBenchmarkResult(label=label, success=False, error="Benchmark harness did not emit timing.")
                runs_ms.append(round(float(found["ms"]), 4))
                peaks_kb.append(round(float(found["peak_kb"]), 2))
            except subprocess.TimeoutExpired:
                return VariantBenchmarkResult(
                    label=label,
                    success=False,
                    error=f"Benchmark run timed out after {settings.sandbox_timeout_seconds}s.",
                )

    return VariantBenchmarkResult(
        label=label,
        success=True,
        iterations=len(runs_ms),
        runs_ms=runs_ms,
        mean_ms=round(statistics.mean(runs_ms), 4),
        median_ms=round(statistics.median(runs_ms), 4),
        min_ms=round(min(runs_ms), 4),
        max_ms=round(max(runs_ms), 4),
        stddev_ms=round(statistics.stdev(runs_ms), 4) if len(runs_ms) > 1 else 0.0,
        peak_memory_kb=round(max(peaks_kb), 2) if peaks_kb else None,
    )


def _benchmark_cpp(code: str, label: str, iterations: int, stdin_data: str, opt_level: str) -> VariantBenchmarkResult:
    settings = get_settings()
    safe_opt = opt_level if opt_level in ("-O0", "-O1", "-O2", "-O3") else "-O2"

    with tempfile.TemporaryDirectory(prefix="yukti_bench_cpp_") as tmpdir:
        src_path = os.path.join(tmpdir, "main.cpp")
        exe_path = os.path.join(tmpdir, "main.exe" if os.name == "nt" else "main")
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(code)

        cproc = subprocess.run(
            ["g++", "-std=c++17", safe_opt, src_path, "-o", exe_path],
            capture_output=True,
            text=True,
            timeout=settings.sandbox_timeout_seconds,
            cwd=tmpdir,
            env=_restricted_env(),
        )
        if cproc.returncode != 0:
            return VariantBenchmarkResult(label=label, success=False, error=(cproc.stderr or "Compilation failed")[:1000])

        runs_ms: List[float] = []
        for _ in range(iterations):
            try:
                t0 = time.perf_counter_ns()
                rproc = subprocess.run(
                    [exe_path],
                    input=stdin_data,
                    capture_output=True,
                    text=True,
                    timeout=settings.sandbox_timeout_seconds,
                    cwd=tmpdir,
                    env=_restricted_env(),
                )
                t1 = time.perf_counter_ns()
                if rproc.returncode != 0:
                    return VariantBenchmarkResult(
                        label=label,
                        success=False,
                        error=(rproc.stderr or f"Exited with code {rproc.returncode}")[:1000],
                    )
                runs_ms.append(round((t1 - t0) / 1e6, 4))
            except subprocess.TimeoutExpired:
                return VariantBenchmarkResult(
                    label=label,
                    success=False,
                    error=f"Execution timed out after {settings.sandbox_timeout_seconds}s.",
                )

    return VariantBenchmarkResult(
        label=label,
        success=True,
        iterations=len(runs_ms),
        runs_ms=runs_ms,
        mean_ms=round(statistics.mean(runs_ms), 4),
        median_ms=round(statistics.median(runs_ms), 4),
        min_ms=round(min(runs_ms), 4),
        max_ms=round(max(runs_ms), 4),
        stddev_ms=round(statistics.stdev(runs_ms), 4) if len(runs_ms) > 1 else 0.0,
        peak_memory_kb=None,
    )


def run_benchmark(
    original_code: str,
    optimized_code: Optional[str],
    language: str,
    iterations: int = 5,
    stdin_data: str = "",
    opt_level: str = "-O2",
) -> BenchmarkResponse:
    tc = detect_toolchains()
    env_meta = get_environment_metadata()
    iters = max(1, min(20, iterations))

    if language == "python":
        orig_res = _benchmark_python(original_code, "original", iters, stdin_data)
        opt_res = _benchmark_python(optimized_code, "optimized", iters, stdin_data) if optimized_code else None
        speedup = None
        if orig_res.success and opt_res and opt_res.success and opt_res.mean_ms and opt_res.mean_ms > 0 and orig_res.mean_ms:
            speedup = round(orig_res.mean_ms / opt_res.mean_ms, 3)

        return BenchmarkResponse(
            language="python",
            compiler_version=tc["python"].version or "Python",
            compiler_flags="-I (isolated mode)",
            environment=env_meta,
            original=orig_res,
            optimized=opt_res,
            speedup_factor=speedup,
            notes=[
                "Measured in isolated Python subprocesses using time.perf_counter_ns() and tracemalloc.",
            ],
        )

    if language == "cpp":
        if not tc["g++"].available:
            return BenchmarkResponse(
                language="cpp",
                compiler_version="Unavailable",
                compiler_flags=opt_level,
                environment=env_meta,
                original=VariantBenchmarkResult(label="original", success=False, error="g++ not found on PATH."),
                notes=["C++ benchmarking requires g++ on PATH."],
            )
        safe_opt = opt_level if opt_level in ("-O0", "-O1", "-O2", "-O3") else "-O2"
        orig_res = _benchmark_cpp(original_code, "original", iters, stdin_data, safe_opt)
        opt_res = _benchmark_cpp(optimized_code, "optimized", iters, stdin_data, safe_opt) if optimized_code else None
        speedup = None
        if orig_res.success and opt_res and opt_res.success and opt_res.mean_ms and opt_res.mean_ms > 0 and orig_res.mean_ms:
            speedup = round(orig_res.mean_ms / opt_res.mean_ms, 3)
        return BenchmarkResponse(
            language="cpp",
            compiler_version=tc["g++"].version or "g++",
            compiler_flags=f"-std=c++17 {safe_opt}",
            environment=env_meta,
            original=orig_res,
            optimized=opt_res,
            speedup_factor=speedup,
            notes=[
                "Wall-clock subprocess invocation timing around compiled native binary (includes process startup overhead).",
            ],
        )

    return BenchmarkResponse(
        language=language,
        compiler_version="N/A",
        compiler_flags="N/A",
        environment=env_meta,
        original=VariantBenchmarkResult(
            label="original",
            success=False,
            error=f"Benchmarking is currently implemented for Python and C++ (not '{language}').",
        ),
        notes=["Use Python or C++ for live execution benchmarks."],
    )
