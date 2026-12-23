from typing import Optional
from pydantic import BaseModel, Field
from app.analyzers.ai_pattern_analyzer import AIPatternReport
from app.analyzers.code_intelligence import CodeIntelligenceReport
from app.parsers.ast_parser import ParsedStructure


class AnalyzeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=100_000)
    language: Optional[str] = Field(default="auto")
    filename: Optional[str] = None


class AnalyzeResponse(BaseModel):
    detected_language: str
    detection_confidence: float
    detection_reason: str
    structure: ParsedStructure
    intelligence: CodeIntelligenceReport
    ai_patterns: AIPatternReport
