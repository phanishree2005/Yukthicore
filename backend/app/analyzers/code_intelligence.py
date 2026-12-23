import ast
import hashlib
import re
from typing import Dict, List
from pydantic import BaseModel, Field
from app.parsers.ast_parser import ParsedStructure


class QualityFinding(BaseModel):
    category: str
    severity: str = Field(description="info | warning | high")
    line: int
    title: str
    detail: str
    recommendation: str


class CodeIntelligenceReport(BaseModel):
    status: str = Field(description="ok | parse_error")
    maintainability_note: str
    avg_cyclomatic_complexity: float
    max_cyclomatic_complexity: int
    duplication_blocks: int
    nested_loop_count: int
    findings: List[QualityFinding] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


def _detect_duplicate_blocks(code: str, window: int = 4) -> List[int]:
    """Detect repeated normalized multi-line code blocks (returning first duplicate line numbers)."""
    lines = [re.sub(r"\s+", " ", ln.strip()) for ln in code.splitlines()]
    seen: Dict[str, int] = {}
    dup_lines: List[int] = []
    for idx in range(len(lines) - window + 1):
        chunk = lines[idx : idx + window]
        if any(len(c) < 4 or c.startswith(("#", "//")) for c in chunk):
            continue
        digest = hashlib.sha256("\n".join(chunk).encode()).hexdigest()
        if digest in seen:
            dup_lines.append(idx + 1)
        else:
            seen[digest] = idx + 1
    return dup_lines


def _analyze_python_ast(code: str) -> tuple[List[QualityFinding], int]:
    findings: List[QualityFinding] = []
    nested_loops = 0
    tree = ast.parse(code)

    # 1. Nested loops & repeated pure calls inside loops
    class LoopVisitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.loop_depth = 0

        def visit_For(self, node: ast.For) -> None:
            self._handle_loop(node)

        def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
            self._handle_loop(node)

        def visit_While(self, node: ast.While) -> None:
            self._handle_loop(node)

        def _handle_loop(self, node: ast.AST) -> None:
            nonlocal nested_loops
            self.loop_depth += 1
            if self.loop_depth >= 2:
                nested_loops += 1
                findings.append(
                    QualityFinding(
                        category="complexity",
                        severity="warning",
                        line=getattr(node, "lineno", 1),
                        title="Nested loop detected",
                        detail=f"Loop nested at depth {self.loop_depth}, which may introduce O(n^{self.loop_depth}) scaling.",
                        recommendation="Consider hash-map indexing, early termination, or vectorization if data sizes grow.",
                    )
                )
            # Check for repeated len()/sorted() calls in loop test or body
            if isinstance(node, ast.While):
                for sub in ast.walk(node.test):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id in ("len", "sorted", "sum"):
                        findings.append(
                            QualityFinding(
                                category="performance",
                                severity="info",
                                line=node.lineno,
                                title=f"Repeated `{sub.func.id}()` in while condition",
                                detail="Condition recomputes an aggregate/length on every iteration.",
                                recommendation="Hoist invariant computations outside the loop when the underlying container is unchanged.",
                            )
                        )
            self.generic_visit(node)
            self.loop_depth -= 1

    LoopVisitor().visit(tree)

    # 2. Unreachable code after return/raise/break/continue & unused variables
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            for i, stmt in enumerate(body[:-1]):
                if isinstance(stmt, (ast.Return, ast.Raise)):
                    next_stmt = body[i + 1]
                    findings.append(
                        QualityFinding(
                            category="dead_code",
                            severity="warning",
                            line=next_stmt.lineno,
                            title="Unreachable code after terminal statement",
                            detail=f"Statement in `{node.name}` follows an unconditional `{type(stmt).__name__.lower()}`.",
                            recommendation="Remove unreachable statements to keep control flow clean.",
                        )
                    )
                    break

            # Unused local assignments (excluding _ prefixed)
            assigned: Dict[str, int] = {}
            loaded: set[str] = set()
            arg_names = {a.arg for a in node.args.args}
            for sub in ast.walk(node):
                if isinstance(sub, ast.Name):
                    if isinstance(sub.ctx, ast.Store) and not sub.id.startswith("_") and sub.id not in arg_names:
                        assigned.setdefault(sub.id, sub.lineno)
                    elif isinstance(sub.ctx, ast.Load):
                        loaded.add(sub.id)
            for var_name, line_no in assigned.items():
                if var_name not in loaded:
                    findings.append(
                        QualityFinding(
                            category="dead_code",
                            severity="info",
                            line=line_no,
                            title=f"Unused local variable `{var_name}`",
                            detail=f"Variable `{var_name}` is assigned in `{node.name}` but never read.",
                            recommendation=f"Remove `{var_name}` or prefix with `_` if intentionally ignored.",
                        )
                    )

            # Naming convention check (non-loop single-char variables)
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assign):
                    for target in sub.targets:
                        if isinstance(target, ast.Name) and len(target.id) == 1 and target.id not in ("i", "j", "k", "x", "y", "z", "_"):
                            findings.append(
                                QualityFinding(
                                    category="naming",
                                    severity="info",
                                    line=sub.lineno,
                                    title=f"Cryptic single-character variable `{target.id}`",
                                    detail="Single-letter names outside loop/math contexts reduce readability.",
                                    recommendation="Rename to a descriptive domain identifier.",
                                )
                            )

    return findings, nested_loops


def _analyze_cpp_heuristics(code: str) -> tuple[List[QualityFinding], int]:
    findings: List[QualityFinding] = []
    nested_loops = 0
    lines = code.splitlines()
    brace_loop_stack: List[int] = []

    for idx, raw in enumerate(lines, start=1):
        line = raw.strip()
        if re.match(r"^(for|while)\s*\(", line):
            brace_loop_stack.append(idx)
            if len(brace_loop_stack) >= 2:
                nested_loops += 1
                findings.append(
                    QualityFinding(
                        category="complexity",
                        severity="warning",
                        line=idx,
                        title="Nested loop detected",
                        detail=f"Loop nested at depth {len(brace_loop_stack)}.",
                        recommendation="Evaluate algorithmic complexity or cache-locality / tiling optimizations.",
                    )
                )
        if "}" in line and brace_loop_stack:
            brace_loop_stack.pop()
        if "using namespace std;" in line:
            findings.append(
                QualityFinding(
                    category="style",
                    severity="info",
                    line=idx,
                    title="Global `using namespace std;`",
                    detail="Pulling the entire `std` namespace into scope risks symbol collisions in larger C++ units.",
                    recommendation="Qualify symbols explicitly with `std::`.",
                )
            )
    return findings, nested_loops


def analyze_code_intelligence(code: str, parsed: ParsedStructure) -> CodeIntelligenceReport:
    """Run structural, complexity, duplication, and dead-code intelligence."""
    if not parsed.parse_success:
        return CodeIntelligenceReport(
            status="parse_error",
            maintainability_note="Parsing failed; structural findings are withheld to avoid inaccurate diagnostics.",
            avg_cyclomatic_complexity=0.0,
            max_cyclomatic_complexity=0,
            duplication_blocks=0,
            nested_loop_count=0,
            findings=[],
            recommendations=["Fix syntax errors reported by the parser before running structural analysis."],
        )

    findings: List[QualityFinding] = []
    nested_loops = 0

    if parsed.language == "python":
        py_findings, nested_loops = _analyze_python_ast(code)
        findings.extend(py_findings)
    elif parsed.language in ("cpp", "c", "cuda"):
        cpp_findings, nested_loops = _analyze_cpp_heuristics(code)
        findings.extend(cpp_findings)

    # Function complexity & size checks
    complexities = [f.cyclomatic_complexity for f in parsed.functions]
    avg_comp = round(sum(complexities) / len(complexities), 2) if complexities else 1.0
    max_comp = max(complexities) if complexities else 1

    for fn in parsed.functions:
        if fn.cyclomatic_complexity >= 10:
            findings.append(
                QualityFinding(
                    category="complexity",
                    severity="high",
                    line=fn.start_line,
                    title=f"High cyclomatic complexity in `{fn.name}` ({fn.cyclomatic_complexity})",
                    detail="High branch density makes unit testing and reasoning error-prone.",
                    recommendation="Decompose into smaller, single-responsibility helper functions.",
                )
            )
        if fn.max_nesting_depth >= 4:
            findings.append(
                QualityFinding(
                    category="complexity",
                    severity="warning",
                    line=fn.start_line,
                    title=f"Deep nesting in `{fn.name}` (depth {fn.max_nesting_depth})",
                    detail="Deeply nested blocks obscure the primary execution path.",
                    recommendation="Use early returns / guard clauses to flatten control flow.",
                )
            )

    # Duplication detection
    dup_lines = _detect_duplicate_blocks(code)
    for ln in dup_lines[:5]:
        findings.append(
            QualityFinding(
                category="duplication",
                severity="warning",
                line=ln,
                title="Repeated code block",
                detail="This multi-line block matches an earlier sequence in the file.",
                recommendation="Extract shared logic into a parameterized helper function.",
            )
        )

    # Comment quality check
    if parsed.code_lines > 25 and parsed.comment_lines == 0:
        findings.append(
            QualityFinding(
                category="comments",
                severity="info",
                line=1,
                title="No inline comments or docstrings",
                detail=f"{parsed.code_lines} lines of code with zero explanatory comments.",
                recommendation="Document non-obvious invariants, edge cases, and public interfaces.",
            )
        )

    recs: List[str] = []
    if max_comp >= 10:
        recs.append("Refactor high-complexity functions into focused, testable units.")
    if nested_loops > 0:
        recs.append("Review nested loops for algorithmic optimization or data-structure lookup improvements.")
    if dup_lines:
        recs.append("Consolidate duplicated code blocks into reusable helpers.")
    if not recs:
        recs.append("Code structure is clean with low cyclomatic complexity and minimal duplication.")

    note = (
        f"Analyzed {parsed.code_lines} code lines, {len(parsed.functions)} functions, "
        f"average complexity {avg_comp} (max {max_comp})."
    )

    return CodeIntelligenceReport(
        status="ok",
        maintainability_note=note,
        avg_cyclomatic_complexity=avg_comp,
        max_cyclomatic_complexity=max_comp,
        duplication_blocks=len(dup_lines),
        nested_loop_count=nested_loops,
        findings=findings,
        recommendations=recs,
    )
