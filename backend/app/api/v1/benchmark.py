from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.benchmarking.runner import BenchmarkResponse, run_benchmark
from app.parsers.language_detector import detect_language

router = APIRouter(prefix="/benchmark", tags=["benchmark"])


class BenchmarkRequest(BaseModel):
    original_code: str = Field(..., min_length=1, max_length=100_000)
    optimized_code: Optional[str] = Field(default=None, max_length=100_000)
    language: str = Field(default="auto")
    iterations: int = Field(default=5, ge=1, le=20)
    stdin: str = Field(default="")
    opt_level: str = Field(default="-O2")


@router.post("/run", response_model=BenchmarkResponse)
async def execute_benchmark(payload: BenchmarkRequest) -> BenchmarkResponse:
    lang, _, _ = detect_language(payload.original_code, hint=payload.language)
    return run_benchmark(
        original_code=payload.original_code,
        optimized_code=payload.optimized_code,
        language=lang,
        iterations=payload.iterations,
        stdin_data=payload.stdin,
        opt_level=payload.opt_level,
    )
