from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.gpu_engine.analyzer import GPUAnalysisResponse, analyze_cuda_source

router = APIRouter(prefix="/gpu", tags=["gpu"])


class GPUAnalyzeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=100_000)


@router.post("/analyze", response_model=GPUAnalysisResponse)
async def gpu_analyze(payload: GPUAnalyzeRequest) -> GPUAnalysisResponse:
    return analyze_cuda_source(payload.code)
