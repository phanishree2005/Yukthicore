from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.ai_engine.llm_provider import (
    PROVIDER_DEFAULT_MODELS,
    PROVIDER_MODELS,
    LLMClient,
    get_runtime_llm,
    set_runtime_llm,
)

router = APIRouter(prefix="/settings", tags=["settings"])


class ProviderInfo(BaseModel):
    id: str
    name: str
    configured: bool
    default_model: str
    available_models: List[str]


class LLMSettingsResponse(BaseModel):
    active_provider: str
    active_model: str
    providers: List[ProviderInfo]


class LLMSettingsUpdate(BaseModel):
    provider: str
    model: Optional[str] = None


class LLMTestRequest(BaseModel):
    provider: Optional[str] = None
    model: Optional[str] = None


class LLMTestResponse(BaseModel):
    provider: str
    model: str
    ok: bool
    latency_ms: float
    detail: str


def _build_settings_response() -> LLMSettingsResponse:
    client = LLMClient()
    active_p, active_m = get_runtime_llm()
    providers = [
        ProviderInfo(
            id="groq",
            name="Groq Cloud",
            configured=bool(client.resolve_key("groq")),
            default_model=PROVIDER_DEFAULT_MODELS["groq"],
            available_models=PROVIDER_MODELS["groq"],
        ),
        ProviderInfo(
            id="gemini",
            name="Google Gemini",
            configured=bool(client.resolve_key("gemini")),
            default_model=PROVIDER_DEFAULT_MODELS["gemini"],
            available_models=PROVIDER_MODELS["gemini"],
        ),
        ProviderInfo(
            id="none",
            name="Deterministic Local Engine (No External LLM)",
            configured=True,
            default_model="deterministic",
            available_models=["deterministic"],
        ),
    ]
    return LLMSettingsResponse(
        active_provider=active_p,
        active_model=active_m,
        providers=providers,
    )


@router.get("/llm", response_model=LLMSettingsResponse)
async def get_llm_settings() -> LLMSettingsResponse:
    return _build_settings_response()


@router.post("/llm", response_model=LLMSettingsResponse)
async def update_llm_settings(payload: LLMSettingsUpdate) -> LLMSettingsResponse:
    p = payload.provider.lower().strip()
    if p not in ("groq", "gemini", "none"):
        raise HTTPException(status_code=400, detail=f"Unsupported provider '{payload.provider}'.")
    client = LLMClient()
    if p != "none" and not client.resolve_key(p):
        raise HTTPException(status_code=400, detail=f"Provider '{p}' has no API key configured in backend/.env.")
    set_runtime_llm(p, payload.model)
    return _build_settings_response()


@router.post("/llm/test", response_model=LLMTestResponse)
async def test_llm_settings(payload: LLMTestRequest) -> LLMTestResponse:
    client = LLMClient(provider_override=payload.provider, model_override=payload.model)
    if payload.provider and payload.provider != "none" and not client.resolve_key(payload.provider.lower()):
        raise HTTPException(status_code=400, detail=f"Provider '{payload.provider}' has no API key configured.")
    res = await client.test_connectivity()
    return LLMTestResponse(**res)
