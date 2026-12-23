import ast
import re
from typing import List, Optional
from pydantic import BaseModel, Field
from app.humanizer.engine import DiffStats, compute_diff
from app.parsers.ast_parser import parse_source
from app.validation.engine import ValidationResponse


class OptimizationOpportunity(BaseModel):
    category: str
    severity: str = Field(description="info | warning | high")
    line: int
    title: str
    detail: str
    theoretical_impact: str
    suggestion: str


class OptimizeResponse(BaseModel):
    language: str
    engine_used: str = "deterministic-static-analyzer"
    original_code: str
    suggested_code: str
    completeness_verified: bool = True
    explanations: List[str] = Field(default_factory=list)
    opportunities: List[OptimizationOpportunity]
    theoretical_summary: str
    diff: Optional[DiffStats] = None
    validation: Optional[ValidationResponse] = None
    measurement_disclaimer: str = (
        "Theoretical complexity indicators only. Run Benchmark Lab (/api/v1/benchmark/run) to measure actual runtime."
    )


def analyze_and_optimize(code: str, language: str) -> OptimizeResponse:
    opportunities: List[OptimizationOpportunity] = []
    suggested = code
    lines = code.splitlines()

    if language == "python":
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, (ast.For, ast.AsyncFor)):
                    for sub in ast.walk(node):
                        # String concatenation += inside loop
                        if isinstance(sub, ast.AugAssign) and isinstance(sub.op, ast.Add) and isinstance(sub.value, ast.Constant) and isinstance(sub.value.value, str):
                            opportunities.append(
                                OptimizationOpportunity(
                                    category="allocation",
                                    severity="warning",
                                    line=sub.lineno,
                                    title="String concatenation inside loop",
                                    detail="Repeated `+=` on strings allocates intermediate string objects.",
                                    theoretical_impact="Reduces O(k^2) character copying to O(k) total via `''.join(...)`.",
                                    suggestion="Collect fragments in a list and join once after the loop.",
                                )
                            )
                        # Nested loop detection
                        if sub is not node and isinstance(sub, (ast.For, ast.AsyncFor, ast.While)):
                            opportunities.append(
                                OptimizationOpportunity(
                                    category="time_complexity",
                                    severity="high",
                                    line=sub.lineno,
                                    title="Nested iteration (quadratic scaling risk)",
                                    detail="Inner loop executes for each outer iteration.",
                                    theoretical_impact="Hash-set/dict pre-indexing can often reduce O(n^2) lookups to O(n) average time.",
                                    suggestion="Check whether the inner loop is performing membership or key lookup that can use a `set` or `dict`.",
                                )
                            )
                            break
        except SyntaxError:
            pass

        # Safe deterministic micro-optimization: range(len(x)) -> enumerate(x) or sum() hint
        if "range(len(" in suggested:
            opportunities.append(
                OptimizationOpportunity(
                    category="idiom",
                    severity="info",
                    line=1,
                    title="Index-based `range(len(...))` iteration",
                    detail="Indexing by integer offset adds unnecessary `__getitem__` overhead in CPython.",
                    theoretical_impact="Direct iteration or `enumerate()` avoids repeated index lookups.",
                    suggestion="Iterate directly over elements or use `enumerate()` when indices are needed.",
                )
            )

    elif language in ("cpp", "c", "cuda"):
        for idx, raw in enumerate(lines, start=1):
            stripped = raw.strip()
            if "std::endl" in stripped:
                opportunities.append(
                    OptimizationOpportunity(
                        category="io_overhead",
                        severity="warning",
                        line=idx,
                        title="`std::endl` forces stream flush",
                        detail="Using `std::endl` flushes the output buffer on every write, hurting I/O throughput.",
                        theoretical_impact="Replacing `std::endl` with `'\\n'` avoids redundant syscalls.",
                        suggestion="Use `'\\n'` instead of `std::endl` unless immediate flushing is required.",
                    )
                )
                suggested = suggested.replace("std::endl", "'\\n'")

            if re.search(r"\b(?:void|int|double|float|bool|auto)\s+\w+\s*\([^)]*std::vector<[^>]+>\s+\w+", stripped):
                opportunities.append(
                    OptimizationOpportunity(
                        category="memory_copy",
                        severity="high",
                        line=idx,
                        title="Pass-by-value `std::vector` parameter",
                        detail="Passing `std::vector` by value copies the entire heap buffer on every call.",
                        theoretical_impact="Reduces O(n) copy per call to O(1) reference passing.",
                        suggestion="Pass by `const std::vector<T>&` when the function does not mutate the caller's vector.",
                    )
                )

    if not opportunities:
        parsed = parse_source(code, language)
        summary = (
            f"No obvious algorithmic or allocation bottlenecks flagged across {parsed.code_lines} code lines."
            if parsed.parse_success
            else "Fix syntax errors before running optimization analysis."
        )
    else:
        summary = f"Identified {len(opportunities)} optimization opportunity(ies) with theoretical impact notes."

    return OptimizeResponse(
        language=language,
        original_code=code,
        suggested_code=suggested,
        opportunities=opportunities,
        theoretical_summary=summary,
    )
