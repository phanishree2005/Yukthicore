from app.validation.sandbox import _restricted_env, build_docker_exec_cmd


def test_restricted_env_strips_secrets(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "secret-groq")
    monkeypatch.setenv("GEMINI_API_KEY", "secret-gemini")
    monkeypatch.setenv("DATABASE_URL", "postgres://secret")
    env = _restricted_env()
    assert "GROQ_API_KEY" not in env
    assert "GEMINI_API_KEY" not in env
    assert "DATABASE_URL" not in env


def test_build_docker_exec_cmd_hardening():
    cmd = build_docker_exec_cmd("/tmp/yukti_123", "python:3.12-slim", ["python", "-I", "/workspace/main.py"], 256)
    assert cmd[0] == "docker"
    assert "--network" in cmd and "none" in cmd
    assert "--read-only" in cmd
    assert "--pids-limit" in cmd
    assert "--memory" in cmd and "256m" in cmd
    assert "/tmp/yukti_123:/workspace:ro" in cmd
