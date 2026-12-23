import ast
import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

try:
    import tree_sitter_cpp as tscpp
    from tree_sitter import Language, Parser
    CPP_LANGUAGE = Language(tscpp.language())
    HAS_TREE_SITTER_CPP = True
except Exception:
    CPP_LANGUAGE = None
    HAS_TREE_SITTER_CPP = False


class FunctionInfo(BaseModel):
    name: str
    start_line: int
    end_line: int
    args: List[str] = Field(default_factory=list)
    cyclomatic_complexity: int = 1
    max_nesting_depth: int = 0
    num_lines: int = 0
    calls: List[str] = Field(default_factory=list)
    has_docstring: bool = False


class ClassInfo(BaseModel):
    name: str
    start_line: int
    end_line: int
    methods: List[str] = Field(default_factory=list)


class SyntaxErrorInfo(BaseModel):
    line: int
    column: int
    message: str


class ParsedStructure(BaseModel):
    language: str
    parse_success: bool
    parser_used: str
    syntax_errors: List[SyntaxErrorInfo] = Field(default_factory=list)
    functions: List[FunctionInfo] = Field(default_factory=list)
    classes: List[ClassInfo] = Field(default_factory=list)
    imports: List[str] = Field(default_factory=list)
    total_lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    max_nesting_depth: int = 0
    ast_summary: Optional[Dict[str, Any]] = None


def _python_complexity_and_nesting(node: ast.AST) -> tuple[int, int]:
    complexity = 1
    max_depth = 0

    def visit(n: ast.AST, depth: int) -> None:
        nonlocal complexity, max_depth
        branch_nodes = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.IfExp)
        next_depth = depth
        if isinstance(n, branch_nodes):
            complexity += 1
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
        elif isinstance(n, ast.BoolOp):
            complexity += max(0, len(n.values) - 1)
        for child in ast.iter_child_nodes(n):
            visit(child, next_depth)

    visit(node, 0)
    return complexity, max_depth


def _extract_python_calls(node: ast.AST) -> List[str]:
    calls: List[str] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            if isinstance(child.func, ast.Name):
                calls.append(child.func.id)
            elif isinstance(child.func, ast.Attribute):
                calls.append(child.func.attr)
    return sorted(set(calls))


def parse_python(code: str) -> ParsedStructure:
    lines = code.splitlines()
    total = len(lines)
    blank = sum(1 for ln in lines if not ln.strip())
    comment = sum(1 for ln in lines if ln.strip().startswith("#"))
    code_lines = max(0, total - blank - comment)

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return ParsedStructure(
            language="python",
            parse_success=False,
            parser_used="python.ast",
            syntax_errors=[
                SyntaxErrorInfo(
                    line=exc.lineno or 1,
                    column=exc.offset or 1,
                    message=exc.msg or "SyntaxError",
                )
            ],
            total_lines=total,
            code_lines=code_lines,
            comment_lines=comment,
            blank_lines=blank,
        )

    functions: List[FunctionInfo] = []
    classes: List[ClassInfo] = []
    imports: List[str] = []
    global_max_depth = 0

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for alias in node.names:
                imports.append(f"{mod}.{alias.name}".strip("."))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            comp, depth = _python_complexity_and_nesting(node)
            global_max_depth = max(global_max_depth, depth)
            functions.append(
                FunctionInfo(
                    name=node.name,
                    start_line=node.lineno,
                    end_line=node.end_lineno or node.lineno,
                    args=[a.arg for a in node.args.args],
                    cyclomatic_complexity=comp,
                    max_nesting_depth=depth,
                    num_lines=(node.end_lineno or node.lineno) - node.lineno + 1,
                    calls=_extract_python_calls(node),
                    has_docstring=ast.get_docstring(node) is not None,
                )
            )
        elif isinstance(node, ast.ClassDef):
            methods: List[str] = []
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods.append(item.name)
                    comp, depth = _python_complexity_and_nesting(item)
                    global_max_depth = max(global_max_depth, depth)
                    functions.append(
                        FunctionInfo(
                            name=f"{node.name}.{item.name}",
                            start_line=item.lineno,
                            end_line=item.end_lineno or item.lineno,
                            args=[a.arg for a in item.args.args],
                            cyclomatic_complexity=comp,
                            max_nesting_depth=depth,
                            num_lines=(item.end_lineno or item.lineno) - item.lineno + 1,
                            calls=_extract_python_calls(item),
                            has_docstring=ast.get_docstring(item) is not None,
                        )
                    )
            classes.append(
                ClassInfo(
                    name=node.name,
                    start_line=node.lineno,
                    end_line=node.end_lineno or node.lineno,
                    methods=methods,
                )
            )

    return ParsedStructure(
        language="python",
        parse_success=True,
        parser_used="python.ast",
        functions=functions,
        classes=classes,
        imports=imports,
        total_lines=total,
        code_lines=code_lines,
        comment_lines=comment,
        blank_lines=blank,
        max_nesting_depth=global_max_depth,
        ast_summary={
            "node_count": sum(1 for _ in ast.walk(tree)),
            "top_level_nodes": [type(n).__name__ for n in tree.body],
        },
    )


def _ts_collect_errors(node: Any, errors: List[SyntaxErrorInfo]) -> None:
    if node.type == "ERROR" or node.is_missing:
        errors.append(
            SyntaxErrorInfo(
                line=node.start_point[0] + 1,
                column=node.start_point[1] + 1,
                message="Unexpected syntax or missing token" if node.is_missing else "Syntax error in C/C++ construct",
            )
        )
    for child in node.children:
        _ts_collect_errors(child, errors)


def _ts_cpp_metrics(node: Any) -> tuple[int, int, List[str]]:
    complexity = 1
    max_depth = 0
    calls: List[str] = []
    branch_types = {"if_statement", "for_statement", "for_range_loop", "while_statement", "do_statement", "case_statement", "catch_clause", "conditional_expression"}

    def walk(n: Any, depth: int) -> None:
        nonlocal complexity, max_depth
        next_depth = depth
        if n.type in branch_types:
            complexity += 1
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
        elif n.type == "call_expression" and n.child_count > 0:
            fn_node = n.children[0]
            calls.append(fn_node.text.decode("utf-8", errors="ignore"))
        for child in n.children:
            walk(child, next_depth)

    walk(node, 0)
    return complexity, max_depth, sorted(set(calls))


def parse_cpp_like(code: str, language: str = "cpp") -> ParsedStructure:
    lines = code.splitlines()
    total = len(lines)
    blank = sum(1 for ln in lines if not ln.strip())
    comment = sum(1 for ln in lines if ln.strip().startswith("//") or ln.strip().startswith("/*") or ln.strip().startswith("*"))
    code_lines = max(0, total - blank - comment)

    if not HAS_TREE_SITTER_CPP or CPP_LANGUAGE is None:
        return ParsedStructure(
            language=language,
            parse_success=False,
            parser_used="unavailable",
            syntax_errors=[SyntaxErrorInfo(line=1, column=1, message="tree-sitter-cpp parser is unavailable")],
            total_lines=total,
            code_lines=code_lines,
            comment_lines=comment,
            blank_lines=blank,
        )

    parse_input = code
    if language == "cuda":
        # Normalize CUDA-specific qualifiers & <<<grid, block>>> launch chevrons for tree-sitter-cpp
        parse_input = re.sub(r"<<<[^>]+>>>", "", code)
        parse_input = re.sub(r"\b(?:__global__|__device__|__host__|__shared__)\b", "", parse_input)

    parser = Parser(CPP_LANGUAGE)
    tree = parser.parse(parse_input.encode("utf-8"))
    root = tree.root_node

    errors: List[SyntaxErrorInfo] = []
    _ts_collect_errors(root, errors)

    functions: List[FunctionInfo] = []
    classes: List[ClassInfo] = []
    imports: List[str] = []
    global_max_depth = 0

    def walk_top(n: Any) -> None:
        nonlocal global_max_depth
        if n.type == "preproc_include":
            imports.append(n.text.decode("utf-8", errors="ignore").strip())
        elif n.type == "function_definition":
            decl = n.child_by_field_name("declarator")
            fn_name = decl.text.decode("utf-8", errors="ignore").split("(")[0].strip() if decl else "anonymous"
            comp, depth, calls = _ts_cpp_metrics(n)
            global_max_depth = max(global_max_depth, depth)
            functions.append(
                FunctionInfo(
                    name=fn_name,
                    start_line=n.start_point[0] + 1,
                    end_line=n.end_point[0] + 1,
                    cyclomatic_complexity=comp,
                    max_nesting_depth=depth,
                    num_lines=(n.end_point[0] - n.start_point[0]) + 1,
                    calls=calls,
                )
            )
            return
        elif n.type in ("class_specifier", "struct_specifier"):
            name_node = n.child_by_field_name("name")
            if name_node:
                classes.append(
                    ClassInfo(
                        name=name_node.text.decode("utf-8", errors="ignore"),
                        start_line=n.start_point[0] + 1,
                        end_line=n.end_point[0] + 1,
                    )
                )
        for ch in n.children:
            walk_top(ch)

    walk_top(root)

    return ParsedStructure(
        language=language,
        parse_success=len(errors) == 0,
        parser_used="tree-sitter-cpp",
        syntax_errors=errors[:20],
        functions=functions,
        classes=classes,
        imports=imports,
        total_lines=total,
        code_lines=code_lines,
        comment_lines=comment,
        blank_lines=blank,
        max_nesting_depth=global_max_depth,
        ast_summary={
            "root_type": root.type,
            "child_count": root.child_count,
            "has_errors": root.has_error,
        },
    )


def parse_source(code: str, language: str) -> ParsedStructure:
    if language == "python":
        return parse_python(code)
    if language in ("cpp", "c", "cuda"):
        return parse_cpp_like(code, language=language)

    lines = code.splitlines()
    total = len(lines)
    blank = sum(1 for ln in lines if not ln.strip())
    comment = sum(1 for ln in lines if ln.strip().startswith(("//", "#", "/*", "*")))
    return ParsedStructure(
        language=language,
        parse_success=True,
        parser_used="line-heuristic",
        total_lines=total,
        code_lines=max(0, total - blank - comment),
        comment_lines=comment,
        blank_lines=blank,
    )
