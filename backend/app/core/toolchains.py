import platform
import shutil
import subprocess
import sys
from typing import Dict, Optional
from pydantic import BaseModel


class ToolAvailability(BaseModel):
    available: bool
    version: Optional[str] = None
    path: Optional[str] = None
    notes: Optional[str] = None


def _probe_command(cmd: list[str], timeout: int = 3) -> ToolAvailability:
    exe = shutil.which(cmd[0])
    if not exe:
        return ToolAvailability(
            available=False,
            notes=f"{cmd[0]} executable not found on system PATH.",
        )
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = (proc.stdout or proc.stderr or "").strip().splitlines()
        version_line = output[0].strip() if output else "Detected"
        return ToolAvailability(
            available=proc.returncode == 0,
            version=version_line,
            path=exe,
            notes=None if proc.returncode == 0 else f"Exited with code {proc.returncode}",
        )
    except Exception as exc:
        return ToolAvailability(
            available=False,
            path=exe,
            notes=str(exc),
        )


def detect_toolchains() -> Dict[str, ToolAvailability]:
    """Probe real availability of compilers, runtimes, and GPU toolchains."""
    python_ver = f"Python {sys.version.split()[0]}"
    toolchains: Dict[str, ToolAvailability] = {
        "python": ToolAvailability(
            available=True,
            version=python_ver,
            path=sys.executable,
        ),
        "g++": _probe_command(["g++", "--version"]),
        "clang": _probe_command(["clang", "--version"]),
        "clang++": _probe_command(["clang++", "--version"]),
        "llvm_opt": _probe_command(["opt", "--version"]),
        "nvcc": _probe_command(["nvcc", "--version"]),
        "nvidia_smi": _probe_command(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"]),
        "nsys": _probe_command(["nsys", "--version"]),
        "ncu": _probe_command(["ncu", "--version"]),
        "docker": _probe_command(["docker", "--version"]),
    }
    return toolchains


def get_environment_metadata() -> Dict[str, str]:
    """Return honest host environment metadata for benchmarks and diagnostics."""
    return {
        "os": f"{platform.system()} {platform.release()}",
        "architecture": platform.machine(),
        "processor": platform.processor() or "Unknown",
        "python_version": sys.version.split()[0],
    }
