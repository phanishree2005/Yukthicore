import re
from typing import List
from pydantic import BaseModel, Field


GENERIC_VAR_NAMES = {"data", "result", "temp", "tmp", "item", "items", "obj", "val", "value", "res", "output", "info", "list1", "dict1"}

OBVIOUS_COMMENT_PATTERNS = [
    re.compile(r"^\s*(?:#|//)\s*(?:initialize|create|set|define|declare|return|loop|iterate|check|increment|print)\b", re.IGNORECASE),
    re.compile(r"^\s*(?:#|//)\s*(?:function to|helper function to|this function)\b", re.IGNORECASE),
]


class PatternObservation(BaseModel):
    pattern_type: str
    line: int
    evidence: str
    confidence: str = Field(description="low | medium")
    explanation: str
    recommendation: str


class AIPatternReport(BaseModel):
    disclaimer: str = (
        "Heuristic analysis only. These observations highlight stylistic patterns sometimes associated with "
        "generic or templated code; they are NOT proof of AI authorship."
    )
    heuristic_indicator_level: str = Field(description="minimal | moderate | elevated")
    observations: List[PatternObservation] = Field(default_factory=list)
    readability_recommendations: List[str] = Field(default_factory=list)


def analyze_ai_patterns(code: str, language: str) -> AIPatternReport:
    """Identify heuristic stylistic patterns without claiming authorship certainty."""
    lines = code.splitlines()
    observations: List[PatternObservation] = []

    obvious_comments = 0
    comment_starts: List[str] = []
    generic_var_hits = 0

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if stripped.startswith(("#", "//")):
            for pat in OBVIOUS_COMMENT_PATTERNS:
                if pat.search(stripped):
                    obvious_comments += 1
                    if len(observations) < 12:
                        observations.append(
                            PatternObservation(
                                pattern_type="excessive_explanatory_comment",
                                line=idx,
                                evidence=stripped[:100],
                                confidence="medium",
                                explanation="Comment narrates standard control flow or variable initialization rather than explaining intent.",
                                recommendation="Remove self-evident narration and reserve comments for non-obvious invariants or trade-offs.",
                            )
                        )
                    break
            words = re.findall(r"[a-zA-Z]+", stripped.lstrip("#/ "))
            if len(words) >= 2:
                comment_starts.append(f"{words[0].lower()} {words[1].lower()}")

        # Generic variable assignment heuristic
        assign_match = re.match(r"^(?:let|const|var|auto|int|float|double)?\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*=", stripped)
        if assign_match:
            var_name = assign_match.group(1)
            if var_name.lower() in GENERIC_VAR_NAMES:
                generic_var_hits += 1
                if generic_var_hits <= 4:
                    observations.append(
                        PatternObservation(
                            pattern_type="generic_identifier",
                            line=idx,
                            evidence=stripped[:100],
                            confidence="low",
                            explanation=f"Identifier `{var_name}` is generic and carries little domain meaning.",
                            recommendation=f"Rename `{var_name}` to reflect the specific domain entity or unit.",
                        )
                    )

    # Repetitive comment sentence structure
    if len(comment_starts) >= 4:
        freq: dict[str, int] = {}
        for prefix in comment_starts:
            freq[prefix] = freq.get(prefix, 0) + 1
        repeated = [k for k, v in freq.items() if v >= 3]
        if repeated:
            observations.append(
                PatternObservation(
                    pattern_type="repetitive_comment_phrasing",
                    line=1,
                    evidence=f"Repeated comment opener(s): {', '.join(repeated)}",
                    confidence="medium",
                    explanation="Multiple comments open with identical phrasing, typical of templated explanations.",
                    recommendation="Consolidate or rewrite comments to focus on why the code is structured this way.",
                )
            )

    total_signals = obvious_comments + generic_var_hits
    if total_signals >= 6:
        level = "elevated"
    elif total_signals >= 3:
        level = "moderate"
    else:
        level = "minimal"

    recs: List[str] = []
    if obvious_comments > 0:
        recs.append("Trim comments that merely restate what the next line of code already expresses.")
    if generic_var_hits > 0:
        recs.append("Replace generic names (`data`, `result`, `temp`) with domain-specific identifiers.")
    if not recs:
        recs.append("No notable templated or overly generic stylistic patterns were flagged.")

    return AIPatternReport(
        heuristic_indicator_level=level,
        observations=observations,
        readability_recommendations=recs,
    )
