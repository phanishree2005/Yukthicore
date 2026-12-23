import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import List, Optional
from app.core.config import get_settings


@dataclass
class SandboxResult:
    success: bool
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False


def _restricted_env() -> dict[str, str]:
    """Build a minimal subprocess environment that never leaks API keys or DB secrets."""
    safe_keys = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC")
    return {k: os.environ[k] for k in safe_keys if k in os.environ}


def run_python_sandbox(code: str, stdin_data: str = "", timeout_sec: Optional[int] = None) -> SandboxResult:
    """Execute Python code in an isolated temporary directory with restricted env and strict timeout."""
    settings = get_settings()
    timeout = timeout_sec or settings.sandbox_timeout_seconds

    with tempfile.TemporaryDirectory(prefix="yukti_py_") as tmpdir:
        script_path = os.path.join(tmpdir, "main.py")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(code)

        try:
            proc = subprocess.run(
                [sys.executable, "-I", script_path],
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=tmpdir,
                env=_restricted_env(),
            )
            return SandboxResult(
                success=proc.returncode == 0,
                exit_code=proc.returncode,
                stdout=proc.stdout[:16_000],
                stderr=proc.stderr[:16_000],
                timed_out=False,
            )
        except subprocess.TimeoutExpired as exc:
            return SandboxResult(
                success=False,
                exit_code=-1,
                stdout=(exc.stdout or "")[:4000] if isinstance(exc.stdout, str) else "",
                stderr=f"Execution timed out after {timeout}s.",
                timed_out=True,
            )


def compile_and_run_cpp_sandbox(
    code: str,
    stdin_data: str = "",
    opt_level: str = "-O2",
    timeout_sec: Optional[int] = None,
) -> tuple[SandboxResult, Optional[SandboxResult]]:
    """
    Compile C++ in an isolated temp directory using g++, then run the binary if compilation succeeds.
    Returns (compile_result, run_result_or_none).
    """
    settings = get_settings()
    timeout = timeout_sec or settings.sandbox_timeout_seconds
    safe_opt = opt_level if opt_level in ("-O0", "-O1", "-O2", "-O3") else "-O2"

    with tempfile.TemporaryDirectory(prefix="yukti_cpp_") as tmpdir:
        src_path = os.path.join(tmpdir, "main.cpp")
        exe_name = "main.exe" if os.name == "nt" else "main"
        exe_path = os.path.join(tmpdir, exe_name)
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(code)

        try:
            cproc = subprocess.run(
                ["g++", "-std=c++17", safe_opt, src_path, "-o", exe_path],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=tmpdir,
                env=_restricted_env(),
            )
            compile_res = SandboxResult(
                success=cproc.returncode == 0,
                exit_code=cproc.returncode,
                stdout=cproc.stdout[:8000],
                stderr=cproc.stderr[:8000],
            )
            if cproc.returncode != 0:
                return compile_res, None
        except subprocess.TimeoutExpired:
            return SandboxResult(success=False, exit_code=-1, stdout="", stderr="Compilation timed out.", timed_out=True), None

        try:
            rproc = subprocess.run(
                [exe_path],
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=tmpdir,
                env=_restricted_env(),
            )
            run_res = SandboxResult(
                success=rproc.returncode == 0,
                exit_code=rproc.returncode,
                stdout=rproc.stdout[:16_000],
                stderr=rproc.stderr[:16_000],
            )
            return compile_res, run_res
        except subprocess.TimeoutExpired:
            return compile_res, SandboxResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Execution timed out after {timeout}s.",
                timed_out=True,
            )
