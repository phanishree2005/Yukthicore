from typing import List
from fastapi import APIRouter
from app.core.toolchains import detect_toolchains
from app.schemas.common import LanguageCapabilities, LanguageDescriptor

router = APIRouter(tags=["languages"])


def get_supported_languages() -> List[LanguageDescriptor]:
    """Return language adapters with honest capability declarations."""
    tc = detect_toolchains()
    has_gpp = tc["g++"].available
    has_clang = tc["clang"].available or tc["clang++"].available
    has_nvcc = tc["nvcc"].available

    return [
        LanguageDescriptor(
            id="python",
            name="Python",
            extensions=[".py"],
            support_level="full",
            capabilities=LanguageCapabilities(
                language_detection=True,
                parsing=True,
                structural_analysis=True,
                humanization=True,
                formatting=True,
                syntax_validation=True,
                compilation=True,
                testing=True,
                benchmarking=True,
                compiler_ir=False,
                gpu_analysis=False,
            ),
            notes="Uses Python AST, Tree-sitter, and isolated subprocess execution.",
        ),
        LanguageDescriptor(
            id="cpp",
            name="C++",
            extensions=[".cpp", ".cc", ".cxx", ".hpp", ".h"],
            support_level="full" if has_gpp or has_clang else "partial",
            capabilities=LanguageCapabilities(
                language_detection=True,
                parsing=True,
                structural_analysis=True,
                humanization=True,
                formatting=False,
                syntax_validation=has_gpp or has_clang,
                compilation=has_gpp or has_clang,
                testing=has_gpp or has_clang,
                benchmarking=has_gpp or has_clang,
                compiler_ir=has_clang,
                gpu_analysis=False,
            ),
            notes=(
                "Tree-sitter C++ parsing active; g++ compilation & benchmarking active."
                if has_gpp
                else "Tree-sitter C++ parsing active; C++ compiler not detected on PATH."
            ),
        ),
        LanguageDescriptor(
            id="cuda",
            name="CUDA C++",
            extensions=[".cu", ".cuh"],
            support_level="full" if has_nvcc else "static_only",
            capabilities=LanguageCapabilities(
                language_detection=True,
                parsing=True,
                structural_analysis=True,
                humanization=True,
                formatting=False,
                syntax_validation=has_nvcc,
                compilation=has_nvcc,
                testing=has_nvcc,
                benchmarking=has_nvcc,
                compiler_ir=False,
                gpu_analysis=True,
            ),
            notes=(
                "CUDA static kernel & memory analyzer + nvcc compilation active."
                if has_nvcc
                else "Static CUDA kernel, memory coalescing & divergence analysis active. nvcc not found on PATH."
            ),
        ),
        LanguageDescriptor(
            id="c",
            name="C",
            extensions=[".c", ".h"],
            support_level="partial",
            capabilities=LanguageCapabilities(
                language_detection=True,
                parsing=True,
                structural_analysis=True,
                humanization=True,
                syntax_validation=has_gpp or has_clang,
                compilation=has_gpp or has_clang,
                compiler_ir=has_clang,
            ),
            notes="Supported via C/C++ parser and compiler toolchain.",
        ),
        LanguageDescriptor(
            id="javascript",
            name="JavaScript",
            extensions=[".js", ".mjs", ".cjs"],
            support_level="partial",
            capabilities=LanguageCapabilities(
                language_detection=True,
                structural_analysis=True,
                humanization=True,
            ),
            notes="Heuristic structural analysis and humanization supported.",
        ),
        LanguageDescriptor(
            id="typescript",
            name="TypeScript",
            extensions=[".ts", ".tsx"],
            support_level="partial",
            capabilities=LanguageCapabilities(
                language_detection=True,
                structural_analysis=True,
                humanization=True,
            ),
            notes="Heuristic structural analysis and humanization supported.",
        ),
        LanguageDescriptor(
            id="java",
            name="Java",
            extensions=[".java"],
            support_level="planned",
            capabilities=LanguageCapabilities(language_detection=True),
            notes="Language detection supported; full AST adapter planned.",
        ),
        LanguageDescriptor(
            id="go",
            name="Go",
            extensions=[".go"],
            support_level="planned",
            capabilities=LanguageCapabilities(language_detection=True),
            notes="Language detection supported; full AST adapter planned.",
        ),
        LanguageDescriptor(
            id="rust",
            name="Rust",
            extensions=[".rs"],
            support_level="planned",
            capabilities=LanguageCapabilities(language_detection=True),
            notes="Language detection supported; full AST adapter planned.",
        ),
    ]


@router.get("/languages", response_model=List[LanguageDescriptor])
async def list_languages() -> List[LanguageDescriptor]:
    """List all language adapters and their verified capabilities."""
    return get_supported_languages()
