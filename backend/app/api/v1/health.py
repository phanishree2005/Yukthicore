from fastapi import APIRouter
from app.ai_engine.llm_provider import LLMClient
from app.core.config import get_settings
from app.core.toolchains import detect_toolchains, get_environment_metadata
from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Return service health, environment metadata, and real toolchain availability."""
    settings = get_settings()
    toolchains = detect_toolchains()
    llm = LLMClient()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=get_environment_metadata(),
        toolchains={k: v.model_dump() for k, v in toolchains.items()},
        llm_configured=llm.is_configured,
        llm_provider=llm.active_provider,
    )
