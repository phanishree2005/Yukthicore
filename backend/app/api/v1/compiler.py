from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.compiler_engine.analyzer import CompilerAnalysisResponse, IRResponse, analyze_compiler, generate_ir
from app.parsers.language_detector import detect_language

router = APIRouter(prefix="/compiler", tags=["compiler"])


class CompilerRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=100_000)
    language: str = Field(default="auto")
    opt_level: str = Field(default="-O2")


@router.post("/analyze", response_model=CompilerAnalysisResponse)
async def compiler_analyze(payload: CompilerRequest) -> CompilerAnalysisResponse:
    lang, _, _ = detect_language(payload.code, hint=payload.language)
    return analyze_compiler(payload.code, lang)


@router.post("/ir", response_model=IRResponse)
async def compiler_ir(payload: CompilerRequest) -> IRResponse:
    lang, _, _ = detect_language(payload.code, hint=payload.language)
    return generate_ir(payload.code, lang, opt_level=payload.opt_level)
