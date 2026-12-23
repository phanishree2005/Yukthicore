from fastapi.testclient import TestClient
from hypothesis import given, strategies as st
from app.humanizer.engine import compute_diff, deterministic_humanize
from app.main import app

client = TestClient(app)


def test_humanize_python_and_diff():
    code = "# Initialize variable\nx = 10   \n\n\nif x == None:\n    pass\n"
    res = client.post(
        "/api/v1/humanize",
        json={"code": code, "language": "python", "mode": "clean_readable", "provider": "none"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["syntax_valid"] is True
    assert "is None" in body["transformed_code"]
    assert "# Initialize variable" not in body["transformed_code"]
    assert body["diff"]["removed_lines"] >= 1


def test_compare_and_explain_endpoints():
    orig = "def add(a, b):\n    return a + b\n"
    trans = "def add(a: int, b: int) -> int:\n    return a + b\n"
    cmp_res = client.post("/api/v1/compare", json={"original_code": orig, "transformed_code": trans})
    assert cmp_res.status_code == 200
    assert cmp_res.json()["added_lines"] == 1

    exp_res = client.post("/api/v1/explain", json={"code": orig, "language": "python"})
    assert exp_res.status_code == 200
    assert len(exp_res.json()["functions"]) == 1


@given(st.text(alphabet=st.characters(whitelist_categories=("L", "N", "Zs")), min_size=1, max_size=80))
def test_property_diff_identical_is_empty(text: str):
    diff = compute_diff(text, text)
    assert diff.added_lines == 0
    assert diff.removed_lines == 0
    assert diff.unified_diff == ""


def test_deterministic_humanize_preserves_valid_syntax():
    sample = "def f(a):\n    if a == True:\n        return 1\n    return 0\n"
    out, steps = deterministic_humanize(sample, "python", "simplified")
    assert "if a:" in out
    assert len(steps) >= 1
