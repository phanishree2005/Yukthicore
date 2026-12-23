from fastapi import APIRouter
from app.analyzers.ai_pattern_analyzer import analyze_ai_patterns
from app.analyzers.code_intelligence import analyze_code_intelligence
from app.parsers.ast_parser import parse_source
from app.parsers.language_detector import detect_language
from app.schemas.analyze import AnalyzeRequest, AnalyzeResponse

router = APIRouter(tags=["analyze"])


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_code(payload: AnalyzeRequest) -> AnalyzeResponse:
    """Detect language, parse AST/Tree-sitter structure, run intelligence & heuristic AI pattern analysis."""
    lang, conf, reason = detect_language(
        code=payload.code,
        filename=payload.filename,
        hint=payload.language,
    )
    parsed = parse_source(payload.code, lang)
    intelligence = analyze_code_intelligence(payload.code, parsed)
    ai_patterns = analyze_ai_patterns(payload.code, lang)

    return AnalyzeResponse(
        detected_language=lang,
        detection_confidence=conf,
        detection_reason=reason,
        structure=parsed,
        intelligence=intelligence,
        ai_patterns=ai_patterns,
    )
