import difflib
import re
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field
from app.analyzers.ai_pattern_analyzer import OBVIOUS_COMMENT_PATTERNS
from app.parsers.ast_parser import parse_source


HUMANIZE_MODES = {
    "clean_readable": "Clean and Readable",
    "professional": "Professional Developer Style",
    "beginner_friendly": "Beginner-Friendly",
    "idiomatic": "Idiomatic Language Style",
    "maintainability": "Maintainability-Focused",
    "simplified": "Simplified Code",
}


class TransformationStep(BaseModel):
    category: str
    description: str
    line_reference: Optional[int] = None


class DiffStats(BaseModel):
    added_lines: int
    removed_lines: int
    modified_lines: int
    unified_diff: str


def compute_diff(original: str, transformed: str) -> DiffStats:
    orig_lines = original.splitlines(keepends=True)
    trans_lines = transformed.splitlines(keepends=True)
    diff_lines = list(
        difflib.unified_diff(
            orig_lines,
            trans_lines,
            fromfile="original",
            tofile="transformed",
            lineterm="",
        )
    )
    added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
    removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))
    modified = min(added, removed)
    return DiffStats(
        added_lines=added,
        removed_lines=removed,
        modified_lines=modified,
        unified_diff="".join(diff_lines),
    )


def deterministic_humanize(code: str, language: str, mode: str) -> Tuple[str, List[TransformationStep]]:
    """
    Deterministic, behavior-preserving source cleanup and idiomatic refinement.
    Used when no external LLM key is configured or as a safe fallback.
    """
    lines = code.splitlines()
    out_lines: List[str] = []
    steps: List[TransformationStep] = []
    removed_comments = 0
    trimmed_trailing_ws = 0
    collapsed_blanks = 0
    prev_blank = False

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()

        # Remove redundant narrating comments in clean/professional/simplified/idiomatic modes
        if mode != "beginner_friendly" and stripped.startswith(("#", "//")):
            if any(p.search(stripped) for p in OBVIOUS_COMMENT_PATTERNS):
                removed_comments += 1
                continue

        # Trim trailing whitespace
        cleaned = raw.rstrip()
        if cleaned != raw:
            trimmed_trailing_ws += 1

        # Collapse multiple consecutive blank lines
        if cleaned == "":
            if prev_blank:
                collapsed_blanks += 1
                continue
            prev_blank = True
        else:
            prev_blank = False

        # Safe Python boolean comparisons: `== True` / `== False` / `== None`
        if language == "python":
            new_cleaned = re.sub(r"\bis\s+None\b|\s*==\s*None\b", " is None", cleaned) if "== None" in cleaned else cleaned
            if new_cleaned != cleaned:
                steps.append(
                    TransformationStep(
                        category="idiomatic",
                        description="Replaced `== None` with idiomatic `is None`.",
                        line_reference=idx,
                    )
                )
                cleaned = new_cleaned

            if " == True" in cleaned:
                cleaned = cleaned.replace(" == True", "")
                steps.append(
                    TransformationStep(
                        category="simplified",
                        description="Simplified redundant `== True` comparison.",
                        line_reference=idx,
                    )
                )

        out_lines.append(cleaned)

    if removed_comments:
        steps.append(
            TransformationStep(
                category="comments",
                description=f"Removed {removed_comments} redundant comment(s) that narrated obvious control flow.",
            )
        )
    if trimmed_trailing_ws:
        steps.append(
            TransformationStep(
                category="formatting",
                description=f"Trimmed trailing whitespace on {trimmed_trailing_ws} line(s).",
            )
        )
    if collapsed_blanks:
        steps.append(
            TransformationStep(
                category="formatting",
                description=f"Collapsed {collapsed_blanks} excessive blank line(s).",
            )
        )

    transformed = "\n".join(out_lines)
    if code.endswith("\n") and not transformed.endswith("\n"):
        transformed += "\n"

    if not steps:
        steps.append(
            TransformationStep(
                category="inspection",
                description="Source code is already clean under deterministic rules; no structural changes required.",
            )
        )

    # Verify syntax of transformed code
    parsed = parse_source(transformed, language)
    if not parsed.parse_success:
        # Never return syntactically broken code from deterministic transform
        return code, [
            TransformationStep(
                category="safety_rollback",
                description="Reverted transformation because syntax verification failed on the candidate output.",
            )
        ]

    return transformed, steps
