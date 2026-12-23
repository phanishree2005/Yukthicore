from typing import List, Optional
from pydantic import BaseModel, Field
from app.humanizer.engine import DiffStats, TransformationStep


class HumanizeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=100_000)
    language: str = Field(default="auto")
    mode: str = Field(default="clean_readable")
    provider: Optional[str] = Field(default=None)


class HumanizeResponse(BaseModel):
    language: str
    mode: str
    mode_label: str
    engine_used: str
    transformed_code: str
    syntax_valid: bool
    completeness_verified: bool = True
    semantic_equivalence_note: str
    explanations: List[TransformationStep]
    diff: DiffStats


class CompareRequest(BaseModel):
    original_code: str = Field(..., min_length=1, max_length=100_000)
    transformed_code: str = Field(..., min_length=1, max_length=100_000)


class ExplainRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=100_000)
    language: str = Field(default="auto")
    provider: Optional[str] = Field(default=None)


class ExplainResponse(BaseModel):
    language: str
    engine_used: str = "deterministic-ast"
    summary: str
    functions: List[dict]
    classes: List[str]
    imports: List[str]
    complexity_notes: List[str]
