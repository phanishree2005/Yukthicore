import re
from fastapi import APIRouter, HTTPException
from app.ai_engine.llm_provider import LLMClient, LLMProviderError
from app.humanizer.engine import HUMANIZE_MODES, DiffStats, TransformationStep, compute_diff, deterministic_humanize
from app.parsers.ast_parser import parse_source
from app.parsers.language_detector import detect_language
from app.schemas.humanize import CompareRequest, ExplainRequest, ExplainResponse, HumanizeRequest, HumanizeResponse
from app.validation.completeness import verify_code_completeness

router = APIRouter(tags=["humanize"])


def _strip_code_fences(text: str) -> str:
    match = re.search(r"```[a-zA-Z0-9_+]*\n(.*?)```", text, re.DOTALL)
    return match.group(1) if match else text.strip()


@router.post("/humanize", response_model=HumanizeResponse)
async def humanize_code(payload: HumanizeRequest) -> HumanizeResponse:
    """Transform the complete source file for readability, maintainability, or idiomatic style."""
    lang, _, _ = detect_language(payload.code, hint=payload.language)
    mode = payload.mode if payload.mode in HUMANIZE_MODES else "clean_readable"
    mode_label = HUMANIZE_MODES[mode]

    llm = LLMClient(provider_override=payload.provider)
    engine_used = "deterministic-ast-rule-engine"
    transformed = payload.code
    steps: list[TransformationStep] = []
    completeness_verified = True

    if llm.is_configured:
        system_prompt = (
            f"You are YUKTICORE, an expert {lang} engineer. Rewrite the ENTIRE source file in '{mode_label}' style.\n"
            "STRICT RULES:\n"
            "1. Return a JSON object with exact keys: {\"complete_code\": string, \"explanations\": [string]}.\n"
            "2. `complete_code` MUST contain the COMPLETE, runnable source file from line 1 to the end.\n"
            "3. Preserve ALL original imports, classes, functions, methods, logic, and program entry points.\n"
            "4. NEVER use '...', placeholders, or comments like 'remaining code unchanged'.\n"
            "5. Preserve exact program behavior."
        )
        user_prompt = f"Language: {lang}\nMode: {mode_label}\n\nSource code:\n{payload.code}"

        last_issues: list[str] = []
        provider_error: str | None = None
        succeeded = False

        # Try active provider, and if transport/API fails, fail over to alternate configured provider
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
                        candidate = _strip_code_fences(candidate)

                    comp_check = verify_code_completeness(
                        payload.code,
                        candidate,
                        lang,
                        truncated_by_provider=raw_res.truncated,
                    )
                    if comp_check.is_complete:
                        transformed = candidate
                        engine_used = f"llm:{prov_client.active_provider}/{prov_client.active_model}"
                        raw_expls = data.get("explanations") or []
                        if isinstance(raw_expls, list) and raw_expls:
                            for ex in raw_expls[:10]:
                                steps.append(TransformationStep(category="llm_refactor", description=str(ex)))
                        else:
                            steps.append(
                                TransformationStep(
                                    category="llm_refactor",
                                    description=f"Rewrote complete {lang} file in {mode_label} mode via {prov_client.active_provider}.",
                                )
                            )
                        if prov != llm.active_provider:
                            steps.append(
                                TransformationStep(
                                    category="failover",
                                    description=f"Primary provider '{llm.active_provider}' was unreachable; automatically used '{prov}'.",
                                )
                            )
                        succeeded = True
                        break
                    else:
                        last_issues = comp_check.issues
                except LLMProviderError as exc:
                    provider_error = str(exc)
                    break

        if not succeeded and last_issues:
            # Provider returned incomplete/truncated output twice -> reject explicitly
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Humanization rejected by completeness check: "
                    + "; ".join(last_issues)
                ),
            )
        if not succeeded and provider_error:
            steps.append(
                TransformationStep(
                    category="fallback",
                    description=f"External LLM providers unreachable ({provider_error}); applied deterministic AST rule engine.",
                )
            )

    if engine_used == "deterministic-ast-rule-engine":
        transformed, det_steps = deterministic_humanize(payload.code, lang, mode)
        steps.extend(det_steps)
        completeness_verified = verify_code_completeness(payload.code, transformed, lang).is_complete

    parsed = parse_source(transformed, lang)
    diff = compute_diff(payload.code, transformed)

    return HumanizeResponse(
        language=lang,
        mode=mode,
        mode_label=mode_label,
        engine_used=engine_used,
        transformed_code=transformed,
        syntax_valid=parsed.parse_success,
        completeness_verified=completeness_verified,
        semantic_equivalence_note=(
            "Complete file verified and syntax-checked. Semantic equivalence is NOT proven by syntax alone; "
            "use the Validation Engine (/api/v1/validate) to run differential tests on identical inputs."
        ),
        explanations=steps,
        diff=diff,
    )


@router.post("/compare", response_model=DiffStats)
async def compare_code(payload: CompareRequest) -> DiffStats:
    """Compute structured unified diff and line change counts between original and transformed code."""
    return compute_diff(payload.original_code, payload.transformed_code)


@router.post("/explain", response_model=ExplainResponse)
async def explain_code(payload: ExplainRequest) -> ExplainResponse:
    """Generate a structural, AST-grounded explanation of the submitted code."""
    lang, _, _ = detect_language(payload.code, hint=payload.language)
    parsed = parse_source(payload.code, lang)

    if not parsed.parse_success:
        return ExplainResponse(
            language=lang,
            summary="Source code contains syntax errors; structural explanation cannot be generated reliably.",
            functions=[],
            classes=[],
            imports=[],
            complexity_notes=[f"Line {e.line}: {e.message}" for e in parsed.syntax_errors],
        )

    fn_summaries = [
        {
            "name": f.name,
            "lines": f"{f.start_line}-{f.end_line}",
            "cyclomatic_complexity": f.cyclomatic_complexity,
            "max_nesting": f.max_nesting_depth,
            "calls": f.calls,
        }
        for f in parsed.functions
    ]
    notes = [
        f"Parsed with {parsed.parser_used}: {parsed.code_lines} code lines, {len(parsed.functions)} function(s), {len(parsed.classes)} class(es)."
    ]
    if parsed.max_nesting_depth >= 3:
        notes.append(f"Maximum control-flow nesting depth is {parsed.max_nesting_depth}.")

    summary = (
        f"{lang.upper()} module defining {len(parsed.classes)} class(es) and "
        f"{len(parsed.functions)} function(s) across {parsed.total_lines} lines."
    )
    engine_used = "deterministic-ast"
    llm = LLMClient(provider_override=payload.provider)
    if llm.is_configured:
        try:
            llm_summary = await llm.complete(
                f"You are YUKTICORE. Explain this {lang} code concisely in 2-3 sentences focusing on purpose, control flow, and complexity.",
                payload.code,
                max_tokens=512,
            )
            if llm_summary and llm_summary.strip():
                summary = llm_summary.strip()
                engine_used = f"llm:{llm.active_provider}/{llm.active_model}"
        except LLMProviderError:
            pass

    return ExplainResponse(
        language=lang,
        engine_used=engine_used,
        summary=summary,
        functions=fn_summaries,
        classes=[c.name for c in parsed.classes],
        imports=parsed.imports,
        complexity_notes=notes,
    )
