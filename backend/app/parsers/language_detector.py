from pathlib import Path
from typing import Optional, Tuple


EXT_MAP = {
    ".py": "python",
    ".cu": "cuda",
    ".cuh": "cuda",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".c": "c",
    ".h": "cpp",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".rs": "rust",
    ".go": "go",
    ".java": "java",
    ".php": "php",
    ".cs": "csharp",
    ".kt": "kotlin",
}


def detect_language(code: str, filename: Optional[str] = None, hint: Optional[str] = None) -> Tuple[str, float, str]:
    """
    Detect programming language from explicit hint, filename, or source heuristics.
    Returns (language_id, confidence, reason).
    """
    if hint and hint.lower() != "auto":
        return hint.lower(), 1.0, "Explicitly selected by user"

    if filename:
        ext = Path(filename).suffix.lower()
        if ext in EXT_MAP:
            return EXT_MAP[ext], 0.98, f"Matched file extension {ext}"

    stripped = code.strip()
    if not stripped:
        return "python", 0.3, "Empty input; defaulted to python"

    # CUDA C++ strong indicators
    cuda_tokens = ("__global__", "__device__", "__shared__", "threadIdx.", "blockIdx.", "blockDim.", "cudaMalloc", "cudaMemcpy", "<<<")
    cuda_hits = sum(1 for tok in cuda_tokens if tok in code)
    if cuda_hits >= 2 or ("__global__" in code and "<<<" in code):
        return "cuda", 0.95, f"Detected {cuda_hits} CUDA kernel/runtime markers"

    # Python indicators
    py_score = 0
    for marker in ("def ", "import ", "from ", "elif ", "self.", "__init__", "if __name__ ==", "None", "True", "False"):
        if marker in code:
            py_score += 1
    if ":\n" in code and ";" not in code:
        py_score += 2

    # C / C++ indicators
    cpp_score = 0
    for marker in ("#include", "std::", "cout", "nullptr", "template<", "namespace ", "->"):
        if marker in code:
            cpp_score += 1
    if "int main(" in code or "void " in code:
        cpp_score += 1

    # TypeScript / JavaScript indicators
    ts_score = 0
    js_score = 0
    for marker in ("interface ", ": string", ": number", ": boolean", "type ", "readonly "):
        if marker in code:
            ts_score += 1
    for marker in ("const ", "let ", "function ", "=>", "console.log", "export ", "async "):
        if marker in code:
            js_score += 1

    # Rust / Go / Java
    if "fn main()" in code or "let mut " in code or "println!" in code:
        return "rust", 0.85, "Detected Rust syntax markers"
    if "package main" in code or "func " in code and "fmt." in code:
        return "go", 0.85, "Detected Go syntax markers"
    if "public class " in code or "System.out.println" in code:
        return "java", 0.85, "Detected Java syntax markers"

    if ts_score >= 2 and js_score >= 1:
        return "typescript", 0.85, "Detected TypeScript type annotations"
    if cpp_score > py_score and cpp_score >= 2:
        if "std::" in code or "class " in code or "template" in code or "iostream" in code or "vector" in code:
            return "cpp", 0.88, "Detected C++ headers and standard library markers"
        return "c", 0.78, "Detected C-style preprocessor and function signatures"
    if js_score > py_score and js_score >= 2:
        return "javascript", 0.82, "Detected JavaScript declarations and arrow/console syntax"
    if py_score >= 2:
        return "python", 0.88, "Detected Python indentation and keyword syntax"

    return "python", 0.5, "Fallback default after heuristic scan"
