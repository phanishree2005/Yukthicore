from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

SAMPLE_CODE = """def calc(nums):
    # Initialize variable
    total = 0
    for i in range(len(nums)):
        total = total + nums[i]
    return total
"""


def test_settings_llm_list_and_switch():
    res = client.get("/api/v1/settings/llm")
    assert res.status_code == 200
    data = res.json()
    provider_ids = {p["id"] for p in data["providers"]}
    assert {"groq", "gemini", "none"}.issubset(provider_ids)

    # Switch to gemini
    sw_gem = client.post("/api/v1/settings/llm", json={"provider": "gemini"})
    assert sw_gem.status_code == 200
    assert sw_gem.json()["active_provider"] == "gemini"

    # Switch back to groq
    sw_groq = client.post("/api/v1/settings/llm", json={"provider": "groq"})
    assert sw_groq.status_code == 200
    assert sw_groq.json()["active_provider"] == "groq"


def test_groq_and_gemini_connectivity_and_endpoints():
    for provider in ("groq", "gemini"):
        t_res = client.post("/api/v1/settings/llm/test", json={"provider": provider})
        assert t_res.status_code == 200
        assert t_res.json()["ok"] is True

        h_res = client.post(
            "/api/v1/humanize",
            json={"code": SAMPLE_CODE, "language": "python", "mode": "clean_readable", "provider": provider},
        )
        assert h_res.status_code == 200
        h_body = h_res.json()
        assert h_body["syntax_valid"] is True
        assert h_body["engine_used"].startswith(f"llm:{provider}/")

        e_res = client.post(
            "/api/v1/explain",
            json={"code": SAMPLE_CODE, "language": "python", "provider": provider},
        )
        assert e_res.status_code == 200
        e_body = e_res.json()
        assert e_body["engine_used"].startswith(f"llm:{provider}/")
        assert len(e_body["summary"]) > 20

        o_res = client.post(
            "/api/v1/optimize",
            json={"code": SAMPLE_CODE, "language": "python", "provider": provider},
        )
        assert o_res.status_code == 200
        o_body = o_res.json()
        assert o_body["engine_used"].startswith(f"llm:{provider}/")
        assert len(o_body["suggested_code"].strip()) > 0
