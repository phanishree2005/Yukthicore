import asyncio
import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import httpx
from app.core.config import get_settings

logger = logging.getLogger("yukticore.llm")

PROVIDER_DEFAULT_MODELS: Dict[str, str] = {
    "groq": "openai/gpt-oss-20b",
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "none": "deterministic",
}

PROVIDER_MODELS: Dict[str, List[str]] = {
    "groq": ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"],
    "gemini": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-flash-latest"],
    "none": ["deterministic"],
}

_runtime_provider: Optional[str] = None
_runtime_model: Optional[str] = None


def set_runtime_llm(provider: str, model: Optional[str] = None) -> tuple[str, str]:
    global _runtime_provider, _runtime_model
    p = provider.lower().strip()
    if p not in ("groq", "gemini", "openai", "none"):
        raise ValueError(f"Unsupported provider: {provider}")
    _runtime_provider = p
    _runtime_model = model.strip() if model and model.strip() else PROVIDER_DEFAULT_MODELS[p]
    return _runtime_provider, _runtime_model


def get_runtime_llm() -> tuple[str, str]:
    settings = get_settings()
    if _runtime_provider is not None:
        p = _runtime_provider
        m = _runtime_model or PROVIDER_DEFAULT_MODELS.get(p, "deterministic")
        return p, m

    p = settings.llm_provider.lower().strip()
    if p == "none":
        if settings.groq_api_key:
            p = "groq"
        elif settings.gemini_api_key:
            p = "gemini"

    env_model = settings.llm_model.strip()
    if p == "groq" and (not env_model or env_model in ("gpt-4o-mini", "llama-3.3-70b-versatile", "openai/gpt-oss-120b")):
        m = PROVIDER_DEFAULT_MODELS["groq"]
    elif p == "gemini" and (not env_model or "gemini" not in env_model or env_model == "gemini-2.0-flash"):
        m = PROVIDER_DEFAULT_MODELS["gemini"]
    else:
        m = env_model or PROVIDER_DEFAULT_MODELS.get(p, "deterministic")
    return p, m


class LLMProviderError(Exception):
    pass


@dataclass
class LLMResult:
    text: str
    finish_reason: str
    truncated: bool


class LLMClient:
    """Configurable LLM provider abstraction with structured JSON output, truncation detection, and retries."""

    def __init__(self, provider_override: Optional[str] = None, model_override: Optional[str] = None) -> None:
        self.settings = get_settings()
        self._provider_override = provider_override.lower().strip() if provider_override else None
        self._model_override = model_override.strip() if model_override else None

    def resolve_key(self, provider: str) -> str:
        if provider == "groq" and self.settings.groq_api_key:
            return self.settings.groq_api_key
        if provider == "gemini" and self.settings.gemini_api_key:
            return self.settings.gemini_api_key
        return self.settings.llm_api_key

    @property
    def active_provider(self) -> str:
        if self._provider_override:
            if self._provider_override == "none":
                return "none"
            if self.resolve_key(self._provider_override):
                return self._provider_override
            return "none"
        p, _ = get_runtime_llm()
        if p != "none" and self.resolve_key(p):
            return p
        return "none"

    @property
    def active_model(self) -> str:
        if self._model_override:
            return self._model_override
        if self._provider_override:
            return PROVIDER_DEFAULT_MODELS.get(self._provider_override, "deterministic")
        _, m = get_runtime_llm()
        return m

    @property
    def is_configured(self) -> bool:
        return self.active_provider != "none"

    async def complete_raw(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 8192,
        json_mode: bool = False,
    ) -> Optional[LLMResult]:
        provider = self.active_provider
        if provider == "none":
            return None

        api_key = self.resolve_key(provider)
        model = self.active_model
        retries = max(0, self.settings.llm_max_retries)
        timeout = max(45.0, float(self.settings.llm_timeout_seconds))

        for attempt in range(retries + 1):
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    if provider in ("openai", "groq"):
                        base_url = (
                            "https://api.groq.com/openai/v1/chat/completions"
                            if provider == "groq"
                            else "https://api.openai.com/v1/chat/completions"
                        )
                        payload: Dict[str, Any] = {
                            "model": model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                            "temperature": 0.15,
                            "max_tokens": max_tokens,
                        }
                        if json_mode:
                            payload["response_format"] = {"type": "json_object"}
                        resp = await client.post(
                            base_url,
                            headers={"Authorization": f"Bearer {api_key}"},
                            json=payload,
                        )
                        resp.raise_for_status()
                        choice = resp.json()["choices"][0]
                        content = choice["message"].get("content") or ""
                        finish = str(choice.get("finish_reason") or "stop")
                        truncated = finish.lower() in ("length", "max_tokens")
                        if not content.strip():
                            raise LLMProviderError(f"{provider} returned empty content (finish_reason={finish})")
                        return LLMResult(text=content, finish_reason=finish, truncated=truncated)

                    if provider == "gemini":
                        url = (
                            f"https://generativelanguage.googleapis.com/v1beta/models/"
                            f"{model}:generateContent?key={api_key}"
                        )
                        gen_cfg: Dict[str, Any] = {
                            "temperature": 0.15,
                            "maxOutputTokens": max_tokens,
                        }
                        if json_mode:
                            gen_cfg["responseMimeType"] = "application/json"
                        resp = await client.post(
                            url,
                            json={
                                "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                                "generationConfig": gen_cfg,
                            },
                        )
                        resp.raise_for_status()
                        candidates = resp.json().get("candidates", [])
                        if not candidates:
                            raise LLMProviderError("Gemini returned no candidates")
                        cand = candidates[0]
                        finish = str(cand.get("finishReason") or "STOP")
                        truncated = finish.upper() in ("MAX_TOKENS", "LENGTH")
                        parts = cand.get("content", {}).get("parts", [])
                        content = "".join(part.get("text", "") for part in parts)
                        if not content.strip():
                            raise LLMProviderError(f"Gemini returned empty content (finishReason={finish})")
                        return LLMResult(text=content, finish_reason=finish, truncated=truncated)

                    logger.warning("Unsupported LLM provider '%s'; using deterministic fallback.", provider)
                    return None
            except Exception as exc:
                logger.warning("LLM request attempt %d failed (%s): %s", attempt + 1, provider, type(exc).__name__)
                if attempt < retries:
                    await asyncio.sleep(0.5 * (2**attempt))
                else:
                    raise LLMProviderError(f"LLM provider '{provider}' failed after {retries + 1} attempts.") from exc
        return None

    async def complete(self, system_prompt: str, user_prompt: str, max_tokens: int = 2048) -> Optional[str]:
        res = await self.complete_raw(system_prompt, user_prompt, max_tokens=max_tokens, json_mode=False)
        return res.text if res else None

    async def complete_structured_code(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 8192,
    ) -> Optional[tuple[Dict[str, Any], LLMResult]]:
        """Request structured JSON containing `complete_code` and `explanations`."""
        res = await self.complete_raw(system_prompt, user_prompt, max_tokens=max_tokens, json_mode=True)
        if res is None:
            return None
        try:
            data = json.loads(res.text)
            if not isinstance(data, dict):
                raise ValueError("JSON root is not an object")
            return data, res
        except Exception as exc:
            raise LLMProviderError(f"Structured JSON parse failed: {exc}") from exc

    async def test_connectivity(self) -> dict:
        provider = self.active_provider
        model = self.active_model
        if provider == "none":
            return {
                "provider": "none",
                "model": "deterministic",
                "ok": True,
                "latency_ms": 0.0,
                "detail": "Deterministic local engine active (no external LLM selected).",
            }
        t0 = time.perf_counter_ns()
        try:
            out = await self.complete("Reply with exactly: OK", "ping", max_tokens=256)
            elapsed = round((time.perf_counter_ns() - t0) / 1e6, 2)
            return {
                "provider": provider,
                "model": model,
                "ok": bool(out),
                "latency_ms": elapsed,
                "detail": f"Connected to {provider} ({model}); response received in {elapsed} ms.",
            }
        except Exception as exc:
            elapsed = round((time.perf_counter_ns() - t0) / 1e6, 2)
            return {
                "provider": provider,
                "model": model,
                "ok": False,
                "latency_ms": elapsed,
                "detail": str(exc),
            }
