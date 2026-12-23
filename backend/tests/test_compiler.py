from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_compiler_analyze_and_ir_python():
    code = "def square(x):\n    return x * x\n"
    res = client.post("/api/v1/compiler/analyze", json={"code": code, "language": "python"})
    assert res.status_code == 200
    body = res.json()
    assert body["parser_used"] == "python.ast"
    assert body["ast_tree"]["type"] == "Module"

    ir_res = client.post("/api/v1/compiler/ir", json={"code": code, "language": "python"})
    assert ir_res.status_code == 200
    ir_body = ir_res.json()
    assert ir_body["available"] is True
    assert "BINARY_OP" in ir_body["ir_text"] or "RETURN_VALUE" in ir_body["ir_text"]


def test_compiler_analyze_cpp_and_honest_llvm_status():
    cpp_code = "#include <iostream>\nint main() {\n    int unused = 5;\n    return 0;\n}\n"
    res = client.post("/api/v1/compiler/analyze", json={"code": cpp_code, "language": "cpp"})
    assert res.status_code == 200
    body = res.json()
    assert body["parser_used"] == "tree-sitter-cpp"
    assert body["ast_tree"]["type"] == "translation_unit"

    ir_res = client.post("/api/v1/compiler/ir", json={"code": cpp_code, "language": "cpp"})
    assert ir_res.status_code == 200
    ir_body = ir_res.json()
    # In environments without clang++, must honestly report unavailable instead of inventing IR
    if not ir_body["available"]:
        assert "not installed" in ir_body["unavailable_reason"].lower()
