import re
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.ai_engine.llm_provider import LLMClient, LLMProviderError
from app.humanizer.engine import compute_diff
from app.optimizer.engine import OptimizeResponse, analyze_and_optimize
from app.parsers.language_detector import detect_language
from app.validation.completeness import verify_code_completeness
from app.validation.engine import TestCaseInput, ValidationResponse, validate_code

router = APIRouter(tags=["optimize_validate"])


class OptimizeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=100_000)
    language: str = Field(default="auto")
    provider: Optional[str] = Field(default=None)


class ValidateRequest(BaseModel):
    original_code: str = Field(..., min_length=1, max_length=100_000)
    transformed_code: Optional[str] = Field(default=None, max_length=100_000)
    language: str = Field(default="auto")
    test_cases: List[TestCaseInput] = Field(default_factory=list)


def _strip_fences(text: str) -> str:
    m = re.search(r"```[a-zA-Z0-9_+]*\n(.*?)```", text, re.DOTALL)
    return m.group(1) if m else text.strip()


@router.post("/optimize", response_model=OptimizeResponse)
async def optimize_code(payload: OptimizeRequest) -> OptimizeResponse:
    lang, _, _ = detect_language(payload.code, hint=payload.language)
    res = analyze_and_optimize(payload.code, lang)

    llm = LLMClient(provider_override=payload.provider)
    if llm.is_configured:
        system_prompt = (
            f"You are YUKTICORE, an expert {lang} performance engineer. Optimize the ENTIRE source file.\n"
            "STRICT RULES:\n"
            "1. Return a JSON object with exact keys: {\"complete_code\": string, \"explanations\": [string]}.\n"
            "2. `complete_code` MUST contain the COMPLETE, runnable source file from line 1 to the end.\n"
            "3. Preserve ALL original imports, classes, functions, methods, logic, and program entry points.\n"
            "4. NEVER use '...', placeholders, or comments like 'remaining code unchanged'.\n"
            "5. Avoid unnecessary modifications and preserve exact program behavior."
        )
        user_prompt = f"Language: {lang}\n\nSource code:\n{payload.code}"

        last_issues: list[str] = []
        provider_error: str | None = None
        succeeded = False

        candidate_providers = [llm.active_provider]
        for alt in ("gemini", "groq"):
            if alt not in candidate_providers and llm.resolve_key(alt):
                candidate_providers.append(alt)

        for prov in candidate_providers:
            if succeeded:
                break
            prov_client = LLMClient(provider_override=prov)
            last_issues = []
            for attempt in range(2):
                prompt_to_send = user_prompt
                if attempt > 0 and last_issues:
                    prompt_to_send += (
                        "\n\nPREVIOUS RESPONSE WAS REJECTED FOR INCOMPLETENESS:\n- "
                        + "\n- ".join(last_issues)
                        + "\nReturn the COMPLETE source file with ALL functions, classes, imports, and entry points."
                    )
                try:
                    structured = await prov_client.complete_structured_code(system_prompt, prompt_to_send, max_tokens=8192)
                    if not structured:
                        break
                    data, raw_res = structured
                    candidate = str(data.get("complete_code") or "")
                    if candidate.startswith("```"):
                        candidate = _strip_fences(candidate)

                    comp_check = verify_code_completeness(
                        payload.code,
                        candidate,
                        lang,
                        truncated_by_provider=raw_res.truncated,
                    )
                    if comp_check.is_complete:
                        res.suggested_code = candidate
                        res.engine_used = f"llm:{prov_client.active_provider}/{prov_client.active_model}"
                        raw_expls = data.get("explanations") or []
                        if isinstance(raw_expls, list):
                            res.explanations = [str(e) for e in raw_expls[:10]]
                        if prov != llm.active_provider:
                            res.explanations.append(
                                f"Primary provider '{llm.active_provider}' was unreachable; automatically used '{prov}'."
                            )
                        succeeded = True
                        break
                    else:
                        last_issues = comp_check.issues
                except LLMProviderError as exc:
                    provider_error = str(exc)
                    break

        if not succeeded and last_issues:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Optimization rejected by completeness check: "
                    + "; ".join(last_issues)
                ),
            )
        if not succeeded and provider_error:
            res.explanations.append(
                f"External LLM providers unreachable ({provider_error}); returned deterministic static optimization."
            )

    res.completeness_verified = verify_code_completeness(payload.code, res.suggested_code, lang).is_complete
    res.diff = compute_diff(payload.code, res.suggested_code)
    if lang in ("python", "cpp"):
        res.validation = validate_code(payload.code, res.suggested_code, lang, [])
    return res


@router.post("/validate", response_model=ValidationResponse)
async def validate_transformation(payload: ValidateRequest) -> ValidationResponse:
    lang, _, _ = detect_language(payload.original_code, hint=payload.language)
    return validate_code(
        original_code=payload.original_code,
        transformed_code=payload.transformed_code,
        language=lang,
        test_cases=payload.test_cases,
    )
