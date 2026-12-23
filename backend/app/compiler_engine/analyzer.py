import ast
import dis
import io
import os
import subprocess
import tempfile
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.core.config import get_settings
from app.core.toolchains import detect_toolchains
from app.parsers.ast_parser import CPP_LANGUAGE, HAS_TREE_SITTER_CPP, ParsedStructure, parse_source

if HAS_TREE_SITTER_CPP and CPP_LANGUAGE is not None:
    from tree_sitter import Parser
else:
    Parser = None  # type: ignore


class CompilerDiagnostic(BaseModel):
    severity: str = Field(description="error | warning | note")
    line: int
    column: int
    message: str
    source: str


class CompilerAnalysisResponse(BaseModel):
    language: str
    parser_used: str
    ast_tree: Optional[Dict[str, Any]] = None
    ast_text: str
    diagnostics: List[CompilerDiagnostic] = Field(default_factory=list)
    structure: ParsedStructure
    optimization_observations: List[str] = Field(default_factory=list)
    toolchain_status: Dict[str, Any]


class IRResponse(BaseModel):
    language: str
    ir_kind: str
    available: bool
    ir_text: Optional[str] = None
    toolchain_used: Optional[str] = None
    unavailable_reason: Optional[str] = None
    diagnostics: List[str] = Field(default_factory=list)


def _python_ast_to_dict(node: ast.AST, depth: int = 0, max_depth: int = 6) -> Dict[str, Any]:
    if depth >= max_depth:
        return {"type": type(node).__name__, "truncated": True}
    result: Dict[str, Any] = {"type": type(node).__name__}
    if hasattr(node, "lineno"):
        result["line"] = getattr(node, "lineno")
    children: List[Dict[str, Any]] = []
    for field, value in ast.iter_fields(node):
        if isinstance(value, ast.AST):
            child = _python_ast_to_dict(value, depth + 1, max_depth)
            child["field"] = field
            children.append(child)
        elif isinstance(value, list) and value and all(isinstance(v, ast.AST) for v in value):
            for item in value[:20]:
                child = _python_ast_to_dict(item, depth + 1, max_depth)
                child["field"] = field
                children.append(child)
        elif field in ("name", "id", "arg", "attr", "op") and value is not None:
            result[field] = str(value)
    if children:
        result["children"] = children
    return result


def _ts_node_to_dict(node: Any, depth: int = 0, max_depth: int = 6) -> Dict[str, Any]:
    if depth >= max_depth:
        return {"type": node.type, "truncated": True}
    out: Dict[str, Any] = {
        "type": node.type,
        "line": node.start_point[0] + 1,
    }
    if node.child_count == 0:
        text = node.text.decode("utf-8", errors="ignore").strip()
        if text:
            out["text"] = text[:60]
    else:
        out["children"] = [_ts_node_to_dict(c, depth + 1, max_depth) for c in node.children[:25]]
    return out


def _run_gpp_diagnostics(code: str, language: str) -> List[CompilerDiagnostic]:
    settings = get_settings()
    tc = detect_toolchains()
    if not tc["g++"].available:
        return []

    suffix = ".cpp" if language in ("cpp", "cuda") else ".c"
    diagnostics: List[CompilerDiagnostic] = []
    with tempfile.TemporaryDirectory(prefix="yukti_diag_") as tmpdir:
        src_path = os.path.join(tmpdir, f"source{suffix}")
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(code)
        try:
            proc = subprocess.run(
                ["g++", "-fsyntax-only", "-Wall", "-Wextra", "-fdiagnostics-format=text", src_path],
                capture_output=True,
                text=True,
                timeout=settings.sandbox_timeout_seconds,
                cwd=tmpdir,
            )
            for line in (proc.stderr or "").splitlines():
                # Parse standard g++ format: file:line:col: severity: message
                parts = line.split(":", 4)
                if len(parts) >= 5 and parts[1].strip().isdigit():
                    ln = int(parts[1].strip())
                    col = int(parts[2].strip()) if parts[2].strip().isdigit() else 1
                    sev = parts[3].strip().lower()
                    if sev not in ("error", "warning", "note"):
                        sev = "note"
                    diagnostics.append(
                        CompilerDiagnostic(
                            severity=sev,
                            line=ln,
                            column=col,
                            message=parts[4].strip(),
                            source="g++",
                        )
                    )
        except subprocess.TimeoutExpired:
            diagnostics.append(
                CompilerDiagnostic(severity="error", line=1, column=1, message="Compiler diagnostic timed out.", source="g++")
            )
    return diagnostics


def analyze_compiler(code: str, language: str) -> CompilerAnalysisResponse:
    tc = detect_toolchains()
    parsed = parse_source(code, language)
    diagnostics: List[CompilerDiagnostic] = []
    ast_tree: Optional[Dict[str, Any]] = None
    ast_text = ""
    observations: List[str] = []

    if language == "python":
        try:
            tree = ast.parse(code)
            ast_tree = _python_ast_to_dict(tree)
            ast_text = ast.dump(tree, indent=2)
            observations.append(f"Python AST contains {sum(1 for _ in ast.walk(tree))} nodes.")
        except SyntaxError as exc:
            ast_text = f"SyntaxError at line {exc.lineno}: {exc.msg}"
            diagnostics.append(
                CompilerDiagnostic(
                    severity="error",
                    line=exc.lineno or 1,
                    column=exc.offset or 1,
                    message=exc.msg or "SyntaxError",
                    source="python.ast",
                )
            )
    elif language in ("cpp", "c", "cuda"):
        if HAS_TREE_SITTER_CPP and CPP_LANGUAGE is not None and Parser is not None:
            parser = Parser(CPP_LANGUAGE)
            tree = parser.parse(code.encode("utf-8"))
            ast_tree = _ts_node_to_dict(tree.root_node)
            ast_text = str(tree.root_node)
        if language in ("cpp", "c"):
            diagnostics.extend(_run_gpp_diagnostics(code, language))
            if tc["g++"].available:
                observations.append(f"Diagnostics checked with {tc['g++'].version}.")
        else:
            observations.append("CUDA C++ parsed via Tree-sitter C++ grammar; nvcc diagnostics require CUDA Toolkit.")

    if not tc["clang"].available and not tc["clang++"].available:
        observations.append("Clang/LLVM is not installed on PATH; LLVM IR generation is unavailable in this environment.")

    return CompilerAnalysisResponse(
        language=language,
        parser_used=parsed.parser_used,
        ast_tree=ast_tree,
        ast_text=ast_text[:20_000],
        diagnostics=diagnostics,
        structure=parsed,
        optimization_observations=observations,
        toolchain_status={k: v.model_dump() for k, v in tc.items() if k in ("python", "g++", "clang", "clang++", "llvm_opt", "nvcc")},
    )


def generate_ir(code: str, language: str, opt_level: str = "-O2") -> IRResponse:
    tc = detect_toolchains()
    settings = get_settings()

    if language == "python":
        try:
            compiled = compile(code, "<yukticore>", "exec")
            buf = io.StringIO()
            dis.dis(compiled, file=buf)
            return IRResponse(
                language="python",
                ir_kind="CPython Bytecode (dis)",
                available=True,
                ir_text=buf.getvalue(),
                toolchain_used=tc["python"].version,
            )
        except SyntaxError as exc:
            return IRResponse(
                language="python",
                ir_kind="CPython Bytecode (dis)",
                available=False,
                unavailable_reason=f"SyntaxError at line {exc.lineno}: {exc.msg}",
            )

    if language in ("cpp", "c"):
        compiler = "clang++" if language == "cpp" else "clang"
        if not tc[compiler].available:
            return IRResponse(
                language=language,
                ir_kind="LLVM IR (.ll)",
                available=False,
                unavailable_reason=(
                    f"{compiler} is not installed on PATH. Install LLVM/Clang to enable genuine LLVM IR emission. "
                    "YUKTICORE never fabricates LLVM IR when the toolchain is absent."
                ),
            )

        safe_opt = opt_level if opt_level in ("-O0", "-O1", "-O2", "-O3") else "-O2"
        suffix = ".cpp" if language == "cpp" else ".c"
        with tempfile.TemporaryDirectory(prefix="yukti_ir_") as tmpdir:
            src_path = os.path.join(tmpdir, f"input{suffix}")
            ir_path = os.path.join(tmpdir, "output.ll")
            with open(src_path, "w", encoding="utf-8") as f:
                f.write(code)
            proc = subprocess.run(
                [compiler, "-S", "-emit-llvm", safe_opt, src_path, "-o", ir_path],
                capture_output=True,
                text=True,
                timeout=settings.sandbox_timeout_seconds,
                cwd=tmpdir,
            )
            if proc.returncode != 0:
                return IRResponse(
                    language=language,
                    ir_kind="LLVM IR (.ll)",
                    available=False,
                    toolchain_used=tc[compiler].version,
                    unavailable_reason="Compilation to LLVM IR failed due to source errors.",
                    diagnostics=(proc.stderr or "").splitlines()[:30],
                )
            with open(ir_path, "r", encoding="utf-8") as f:
                ir_text = f.read()
            return IRResponse(
                language=language,
                ir_kind=f"LLVM IR ({safe_opt})",
                available=True,
                ir_text=ir_text[:40_000],
                toolchain_used=tc[compiler].version,
            )

    return IRResponse(
        language=language,
        ir_kind="Intermediate Representation",
        available=False,
        unavailable_reason=f"IR inspection is not supported for '{language}' in this environment.",
    )
