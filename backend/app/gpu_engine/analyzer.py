import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.core.toolchains import detect_toolchains


class KernelInfo(BaseModel):
    name: str
    qualifier: str
    line: int
    uses_shared_memory: bool
    uses_syncthreads: bool
    has_bounds_check: bool


class GPUFinding(BaseModel):
    category: str = Field(description="coalescing | shared_memory | divergence | transfer | launch_config | synchronization")
    severity: str = Field(description="info | warning | high")
    line: int
    title: str
    detail: str
    recommendation: str


class GPUAnalysisResponse(BaseModel):
    analysis_mode: str = Field(description="static_only | toolchain_enabled")
    gpu_available: bool
    cuda_toolchain_available: bool
    toolchain_status: Dict[str, Any]
    kernels: List[KernelInfo] = Field(default_factory=list)
    launch_configurations: List[str] = Field(default_factory=list)
    findings: List[GPUFinding] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    honest_status_note: str


def analyze_cuda_source(code: str) -> GPUAnalysisResponse:
    """Perform static CUDA C++ kernel, memory coalescing, shared-memory, and transfer analysis."""
    tc = detect_toolchains()
    gpu_avail = tc["nvidia_smi"].available
    cuda_avail = tc["nvcc"].available

    lines = code.splitlines()
    kernels: List[KernelInfo] = []
    findings: List[GPUFinding] = []
    launches: List[str] = []

    # 1. Extract __global__ and __device__ kernels
    kernel_pat = re.compile(r"(__global__|__device__)\s+[\w:<>\s\*&]+?\b([a-zA-Z_]\w*)\s*\(")
    for idx, raw in enumerate(lines, start=1):
        m = kernel_pat.search(raw)
        if m:
            qual, kname = m.group(1), m.group(2)
            # Scan next 40 lines for kernel body heuristics
            body_slice = "\n".join(lines[idx - 1 : min(len(lines), idx + 45)])
            uses_shared = "__shared__" in body_slice
            uses_sync = "__syncthreads" in body_slice
            has_bounds = bool(re.search(r"if\s*\([^)]*<\s*\w+", body_slice))
            kernels.append(
                KernelInfo(
                    name=kname,
                    qualifier=qual,
                    line=idx,
                    uses_shared_memory=uses_shared,
                    uses_syncthreads=uses_sync,
                    has_bounds_check=has_bounds,
                )
            )
            if qual == "__global__" and not has_bounds:
                findings.append(
                    GPUFinding(
                        category="launch_config",
                        severity="warning",
                        line=idx,
                        title=f"No explicit bounds check detected in `{kname}`",
                        detail="Grid-sized launches often exceed exact array length N; missing `if (idx < n)` causes out-of-bounds global memory access.",
                        recommendation="Guard global memory reads/writes with `if (idx < n)`.",
                    )
                )

    # 2. Kernel launch configurations <<<grid, block>>>
    launch_pat = re.compile(r"(\w+)\s*<<<\s*([^,>]+)\s*,\s*([^,>]+)(?:,[^>]+)?>>>")
    for idx, raw in enumerate(lines, start=1):
        m = launch_pat.search(raw)
        if m:
            kname, grid_expr, block_expr = m.group(1), m.group(2).strip(), m.group(3).strip()
            launches.append(f"L{idx}: {kname}<<<{grid_expr}, {block_expr}>>>")
            if block_expr.isdigit():
                bs = int(block_expr)
                if bs % 32 != 0:
                    findings.append(
                        GPUFinding(
                            category="launch_config",
                            severity="warning",
                            line=idx,
                            title=f"Block size {bs} is not a multiple of warp size (32)",
                            detail="Non-warp-multiple block sizes leave lanes inactive in the final warp, reducing SM occupancy.",
                            recommendation="Use a multiple of 32 (typically 128 or 256 threads per block).",
                        )
                    )
                if bs > 1024:
                    findings.append(
                        GPUFinding(
                            category="launch_config",
                            severity="high",
                            line=idx,
                            title=f"Block size {bs} exceeds CUDA maximum (1024 threads)",
                            detail="NVIDIA GPUs support at most 1024 threads per block; this launch will fail at runtime.",
                            recommendation="Reduce block size to <= 1024 (e.g., 256) and scale grid dimensions accordingly.",
                        )
                    )

    # 3. Memory coalescing, divergence, synchronization, and CPU-GPU transfers
    in_loop = False
    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if re.match(r"^(for|while)\s*\(", stripped):
            in_loop = True
        if in_loop and "}" in stripped:
            in_loop = False

        # Non-coalesced strided global memory access heuristic
        if re.search(r"\[\s*(?:idx|tid|i)\s*\*\s*(?:stride|[2-9]|\d{2,})\s*\]", stripped):
            findings.append(
                GPUFinding(
                    category="coalescing",
                    severity="high",
                    line=idx,
                    title="Potential non-coalesced strided global memory access",
                    detail="Adjacent threads accessing `idx * stride` defeat 32/128-byte warp memory coalescing.",
                    recommendation="Transpose data layout (SoA vs AoS) or stage tiles into `__shared__` memory so consecutive threads access consecutive addresses.",
                )
            )

        # Warp divergence heuristic
        if re.search(r"if\s*\([^)]*(?:threadIdx\.x|tid)\s*%", stripped):
            findings.append(
                GPUFinding(
                    category="divergence",
                    severity="warning",
                    line=idx,
                    title="Modulo branch on `threadIdx.x` may cause warp divergence",
                    detail="Alternating threads within the same 32-thread warp take different control-flow paths, serializing execution.",
                    recommendation="Group threads by warp (`threadIdx.x / 32`) or use predication/branchless arithmetic.",
                )
            )

        # __syncthreads inside conditional
        if "__syncthreads()" in stripped and ("if" in stripped or (idx > 1 and "if (" in lines[idx - 2])):
            findings.append(
                GPUFinding(
                    category="synchronization",
                    severity="high",
                    line=idx,
                    title="`__syncthreads()` near conditional branch",
                    detail="Calling `__syncthreads()` where not all threads in a block reach it causes undefined behavior or deadlock.",
                    recommendation="Ensure every thread in the threadblock executes `__syncthreads()` uniformly.",
                )
            )

        # Host-device transfer inside loop
        if in_loop and ("cudaMemcpy" in stripped or "cudaMalloc" in stripped):
            findings.append(
                GPUFinding(
                    category="transfer",
                    severity="high",
                    line=idx,
                    title="PCIe memory allocation/transfer inside loop",
                    detail="Repeated `cudaMalloc`/`cudaMemcpy` inside a loop adds severe host-device synchronization and PCIe latency.",
                    recommendation="Hoist allocations outside the loop, reuse device buffers, or overlap transfers with `cudaMemcpyAsync` and streams.",
                )
            )

    recs: List[str] = []
    if kernels and not any(k.uses_shared_memory for k in kernels):
        recs.append("Evaluate `__shared__` memory tiling if kernels repeatedly read overlapping global memory elements.")
    if any(f.category == "coalescing" for f in findings):
        recs.append("Prioritize unit-stride global memory indexing (`threadIdx.x` in the fastest-varying dimension) for warp coalescing.")
    if any(f.category == "transfer" for f in findings):
        recs.append("Minimize host-device `cudaMemcpy` calls and consider pinned memory (`cudaMallocHost`) + CUDA streams.")
    if not recs:
        recs.append("Static CUDA patterns look well-structured; profile on target NVIDIA hardware with Nsight Compute (`ncu`) for occupancy and L2 cache hit rates.")

    note = (
        "CUDA Toolkit and NVIDIA GPU detected; hardware profiling hooks available."
        if (gpu_avail and cuda_avail)
        else "Static CUDA C++ analysis only. No NVIDIA GPU or `nvcc` CUDA Toolkit detected in this environment; "
        "hardware utilization, occupancy, and kernel timing are NOT fabricated."
    )

    return GPUAnalysisResponse(
        analysis_mode="toolchain_enabled" if (gpu_avail and cuda_avail) else "static_only",
        gpu_available=gpu_avail,
        cuda_toolchain_available=cuda_avail,
        toolchain_status={
            k: v.model_dump()
            for k, v in tc.items()
            if k in ("nvcc", "nvidia_smi", "nsys", "ncu", "g++")
        },
        kernels=kernels,
        launch_configurations=launches,
        findings=findings,
        recommendations=recs,
        honest_status_note=note,
    )
