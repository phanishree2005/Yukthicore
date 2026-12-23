from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_optimize_python_and_cpp():
    py_code = "s = ''\nfor i in range(10):\n    s += 'a'\n"
    res = client.post("/api/v1/optimize", json={"code": py_code, "language": "python"})
    assert res.status_code == 200
    assert len(res.json()["opportunities"]) >= 1

    cpp_code = "#include <iostream>\n#include <vector>\nvoid f(std::vector<int> v) { std::cout << v.size() << std::endl; }\n"
    cpp_res = client.post("/api/v1/optimize", json={"code": cpp_code, "language": "cpp", "provider": "none"})
    assert cpp_res.status_code == 200
    assert len(cpp_res.json()["opportunities"]) >= 2
    assert "'\\n'" in cpp_res.json()["suggested_code"]


def test_validate_differential_python_match_and_mismatch():
    orig = "x = int(input())\nprint(x * 2)\n"
    equiv = "val = int(input())\nprint(val + val)\n"
    diff_code = "x = int(input())\nprint(x * 3)\n"

    ok = client.post(
        "/api/v1/validate",
        json={
            "original_code": orig,
            "transformed_code": equiv,
            "language": "python",
            "test_cases": [{"name": "t1", "stdin": "7\n"}],
        },
    )
    assert ok.status_code == 200
    assert ok.json()["behavioral_comparison"] == "equivalent_on_tested_inputs"
    assert ok.json()["test_status"] == "passed"

    bad = client.post(
        "/api/v1/validate",
        json={
            "original_code": orig,
            "transformed_code": diff_code,
            "language": "python",
            "test_cases": [{"name": "t1", "stdin": "7\n"}],
        },
    )
    assert bad.status_code == 200
    assert bad.json()["behavioral_comparison"] == "mismatch_detected"
    assert bad.json()["test_status"] == "failed"


def test_validate_cpp_execution():
    cpp = "#include <iostream>\nint main(){ int x; std::cin >> x; std::cout << x + 1; return 0; }\n"
    res = client.post(
        "/api/v1/validate",
        json={
            "original_code": cpp,
            "transformed_code": cpp,
            "language": "cpp",
            "test_cases": [{"name": "c1", "stdin": "41\n"}],
        },
    )
    assert res.status_code == 200
    assert res.json()["compilation_status"] == "passed"
    assert res.json()["behavioral_comparison"] == "equivalent_on_tested_inputs"
