import re
from typing import List
from pydantic import BaseModel, Field
from app.parsers.ast_parser import parse_source


OMISSION_PATTERNS = [
    re.compile(r"^\s*#\s*(?:\.{3}|remaining code|rest of (?:the )?code|unchanged|omitted|your code here|todo:? implement)", re.IGNORECASE),
    re.compile(r"^\s*//\s*(?:\.{3}|remaining code|rest of (?:the )?code|unchanged|omitted|your code here|todo:? implement)", re.IGNORECASE),
    re.compile(r"^\s*\.\.\.\s*$"),
]


class CompletenessCheckResult(BaseModel):
    is_complete: bool
    issues: List[str] = Field(default_factory=list)


def verify_code_completeness(
    original_code: str,
    candidate_code: str,
    language: str,
    truncated_by_provider: bool = False,
) -> CompletenessCheckResult:
    """
    Verify that transformed/optimized code is a complete, syntactically valid source file
    with no placeholders, truncation, or dropped classes/functions/entry points.
    """
    issues: List[str] = []

    if truncated_by_provider:
        issues.append("Provider reported output token truncation (finish_reason=length/MAX_TOKENS).")

    if not candidate_code or not candidate_code.strip():
        issues.append("Transformed output is empty.")
        return CompletenessCheckResult(is_complete=False, issues=issues)

    # 1. Check for newly introduced omission / placeholder patterns
    orig_lines_lower = {ln.strip().lower() for ln in original_code.splitlines()}
    for idx, raw in enumerate(candidate_code.splitlines(), start=1):
        stripped = raw.strip()
        if stripped.lower() in orig_lines_lower:
            continue
        for pat in OMISSION_PATTERNS:
            if pat.search(raw):
                issues.append(f"Line {idx}: Detected placeholder/omission marker (`{stripped[:60]}`).")
                break

    # 2. Syntax check
    orig_parsed = parse_source(original_code, language)
    cand_parsed = parse_source(candidate_code, language)
    if not cand_parsed.parse_success:
        err_preview = "; ".join(f"L{e.line}: {e.message}" for e in cand_parsed.syntax_errors[:3])
        issues.append(f"Transformed code has syntax errors: {err_preview}")
        return CompletenessCheckResult(is_complete=False, issues=issues)

    # 3. Structural preservation (classes, functions, entry point)
    if orig_parsed.parse_success:
        orig_classes = {c.name for c in orig_parsed.classes}
        cand_classes = {c.name for c in cand_parsed.classes}
        missing_classes = orig_classes - cand_classes
        if missing_classes:
            issues.append(f"Missing original class(es): {', '.join(sorted(missing_classes))}")

        # Top-level functions and methods (allow renaming only if count preserved, otherwise flag missing)
        if len(cand_parsed.functions) < len(orig_parsed.functions):
            orig_fn_names = {f.name for f in orig_parsed.functions}
            cand_fn_names = {f.name for f in cand_parsed.functions}
            missing_fns = orig_fn_names - cand_fn_names
            issues.append(
                f"Function count dropped ({len(orig_parsed.functions)} -> {len(cand_parsed.functions)}); "
                f"missing: {', '.join(sorted(missing_fns)[:5])}"
            )

        # Entry point preservation
        if language == "python" and 'if __name__ == "__main__":' in original_code.replace("'", '"'):
            if 'if __name__ == "__main__":' not in candidate_code.replace("'", '"'):
                issues.append("Missing Python `if __name__ == '__main__':` entry point.")
        if language in ("cpp", "c", "cuda") and re.search(r"\bint\s+main\s*\(", original_code):
            if not re.search(r"\bint\s+main\s*\(", candidate_code):
                issues.append("Missing C/C++ `main()` entry point.")

        # Line-count sanity check for larger files (> 40 lines)
        if orig_parsed.code_lines >= 40 and cand_parsed.code_lines < orig_parsed.code_lines * 0.45:
            issues.append(
                f"Transformed code is suspiciously short ({cand_parsed.code_lines} vs {orig_parsed.code_lines} code lines)."
            )

    return CompletenessCheckResult(is_complete=len(issues) == 0, issues=issues)
