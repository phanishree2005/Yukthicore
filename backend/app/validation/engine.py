from typing import List, Optional
from pydantic import BaseModel, Field
from app.core.toolchains import detect_toolchains
from app.parsers.ast_parser import parse_source
from app.validation.sandbox import compile_and_run_cpp_sandbox, run_python_sandbox


class TestCaseInput(BaseModel):
    name: str = "case_1"
    stdin: str = ""


class DifferentialCaseResult(BaseModel):
    name: str
    stdin: str
    original_exit_code: int
    transformed_exit_code: int
    original_stdout: str
    transformed_stdout: str
    matched: bool


class ValidationResponse(BaseModel):
    language: str
    syntax_valid: bool
    compilation_status: str = Field(description="passed | failed | not_applicable | toolchain_unavailable")
    compilation_details: Optional[str] = None
    test_status: str = Field(description="passed | failed | not_run")
    behavioral_comparison: str = Field(description="equivalent_on_tested_inputs | mismatch_detected | not_compared")
    case_results: List[DifferentialCaseResult] = Field(default_factory=list)
    validation_limitations: List[str] = Field(default_factory=list)


def validate_code(
    original_code: str,
    transformed_code: Optional[str],
    language: str,
    test_cases: List[TestCaseInput],
) -> ValidationResponse:
    tc = detect_toolchains()
    target_code = transformed_code if transformed_code is not None else original_code
    parsed = parse_source(target_code, language)
    syntax_valid = parsed.parse_success

    limitations: List[str] = [
        "Compilation and syntax validity do NOT prove full semantic equivalence across all possible inputs."
    ]

    if not syntax_valid:
        err_msg = "; ".join(f"L{e.line}: {e.message}" for e in parsed.syntax_errors[:5])
        return ValidationResponse(
            language=language,
            syntax_valid=False,
            compilation_status="failed",
            compilation_details=err_msg,
            test_status="not_run",
            behavioral_comparison="not_compared",
            validation_limitations=limitations,
        )

    cases = test_cases or [TestCaseInput(name="default_empty_stdin", stdin="")]

    if language == "python":
        try:
            compile(target_code, "<yukticore_validate>", "exec")
            comp_status = "passed"
            comp_details = "Python bytecode compilation succeeded."
        except SyntaxError as exc:
            return ValidationResponse(
                language="python",
                syntax_valid=False,
                compilation_status="failed",
                compilation_details=str(exc),
                test_status="not_run",
                behavioral_comparison="not_compared",
                validation_limitations=limitations,
            )

        if transformed_code is None:
            res = run_python_sandbox(original_code, cases[0].stdin)
            return ValidationResponse(
                language="python",
                syntax_valid=True,
                compilation_status=comp_status,
                compilation_details=comp_details,
                test_status="passed" if res.success else "failed",
                behavioral_comparison="not_compared",
                case_results=[
                    DifferentialCaseResult(
                        name=cases[0].name,
                        stdin=cases[0].stdin,
                        original_exit_code=res.exit_code,
                        transformed_exit_code=res.exit_code,
                        original_stdout=res.stdout,
                        transformed_stdout=res.stdout,
                        matched=res.success,
                    )
                ],
                validation_limitations=limitations + ["No transformed code supplied; ran single-version execution check."],
            )

        results: List[DifferentialCaseResult] = []
        all_matched = True
        for case in cases:
            orig_res = run_python_sandbox(original_code, case.stdin)
            trans_res = run_python_sandbox(transformed_code, case.stdin)
            matched = (orig_res.exit_code == trans_res.exit_code) and (orig_res.stdout == trans_res.stdout)
            if not matched:
                all_matched = False
            results.append(
                DifferentialCaseResult(
                    name=case.name,
                    stdin=case.stdin,
                    original_exit_code=orig_res.exit_code,
                    transformed_exit_code=trans_res.exit_code,
                    original_stdout=orig_res.stdout,
                    transformed_stdout=trans_res.stdout,
                    matched=matched,
                )
            )

        limitations.append(f"Behavioral comparison verified on {len(results)} finite test input(s) in isolated subprocesses.")
        return ValidationResponse(
            language="python",
            syntax_valid=True,
            compilation_status=comp_status,
            compilation_details=comp_details,
            test_status="passed" if all_matched else "failed",
            behavioral_comparison="equivalent_on_tested_inputs" if all_matched else "mismatch_detected",
            case_results=results,
            validation_limitations=limitations,
        )

    if language == "cpp":
        if not tc["g++"].available:
            limitations.append("g++ compiler not found on PATH; C++ execution validation skipped.")
            return ValidationResponse(
                language="cpp",
                syntax_valid=True,
                compilation_status="toolchain_unavailable",
                compilation_details="g++ executable not found on PATH.",
                test_status="not_run",
                behavioral_comparison="not_compared",
                validation_limitations=limitations,
            )

        results = []
        all_matched = True
        for case in cases:
            c_orig, r_orig = compile_and_run_cpp_sandbox(original_code, case.stdin)
            if not c_orig.success or r_orig is None:
                return ValidationResponse(
                    language="cpp",
                    syntax_valid=True,
                    compilation_status="failed",
                    compilation_details=c_orig.stderr or "Original C++ code failed to compile.",
                    test_status="failed",
                    behavioral_comparison="not_compared",
                    validation_limitations=limitations,
                )
            if transformed_code is None:
                results.append(
                    DifferentialCaseResult(
                        name=case.name,
                        stdin=case.stdin,
                        original_exit_code=r_orig.exit_code,
                        transformed_exit_code=r_orig.exit_code,
                        original_stdout=r_orig.stdout,
                        transformed_stdout=r_orig.stdout,
                        matched=r_orig.success,
                    )
                )
                if not r_orig.success:
                    all_matched = False
            else:
                c_trans, r_trans = compile_and_run_cpp_sandbox(transformed_code, case.stdin)
                if not c_trans.success or r_trans is None:
                    return ValidationResponse(
                        language="cpp",
                        syntax_valid=True,
                        compilation_status="failed",
                        compilation_details=c_trans.stderr or "Transformed C++ code failed to compile.",
                        test_status="failed",
                        behavioral_comparison="not_compared",
                        validation_limitations=limitations,
                    )
                matched = (r_orig.exit_code == r_trans.exit_code) and (r_orig.stdout == r_trans.stdout)
                if not matched:
                    all_matched = False
                results.append(
                    DifferentialCaseResult(
                        name=case.name,
                        stdin=case.stdin,
                        original_exit_code=r_orig.exit_code,
                        transformed_exit_code=r_trans.exit_code,
                        original_stdout=r_orig.stdout,
                        transformed_stdout=r_trans.stdout,
                        matched=matched,
                    )
                )

        return ValidationResponse(
            language="cpp",
            syntax_valid=True,
            compilation_status="passed",
            compilation_details=f"Compiled cleanly with {tc['g++'].version}.",
            test_status="passed" if all_matched else "failed",
            behavioral_comparison=(
                "not_compared"
                if transformed_code is None
                else ("equivalent_on_tested_inputs" if all_matched else "mismatch_detected")
            ),
            case_results=results,
            validation_limitations=limitations,
        )

    limitations.append(f"Runtime differential execution is not yet implemented for '{language}'.")
    return ValidationResponse(
        language=language,
        syntax_valid=syntax_valid,
        compilation_status="not_applicable",
        test_status="not_run",
        behavioral_comparison="not_compared",
        validation_limitations=limitations,
    )
