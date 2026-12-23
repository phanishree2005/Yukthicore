from fastapi.testclient import TestClient
from app.main import app
from app.parsers.ast_parser import parse_source
from app.validation.completeness import verify_code_completeness

client = TestClient(app)

LARGE_PYTHON_PROGRAM = '''import math
import statistics
from dataclasses import dataclass
from typing import List, Dict


@dataclass
class MetricSample:
    label: str
    values: List[float]

    def count(self) -> int:
        return len(self.values)

    def total(self) -> float:
        acc = 0.0
        for i in range(len(self.values)):
            acc = acc + self.values[i]
        return acc


class TelemetryProcessor:
    def __init__(self, scale: float = 1.0):
        self.scale = scale
        self.history: List[float] = []

    def normalize(self, values: List[float]) -> List[float]:
        if len(values) == 0:
            return []
        max_val = max(values)
        if max_val == 0:
            return [0.0 for _ in values]
        out: List[float] = []
        for idx in range(len(values)):
            out.append((values[idx] / max_val) * self.scale)
        return out

    def pairwise_energy(self, values: List[float]) -> float:
        energy = 0.0
        for i in range(len(values)):
            for j in range(len(values)):
                if i != j:
                    energy += abs(values[i] - values[j])
        return round(energy, 4)

    def summarize(self, sample: MetricSample) -> Dict[str, float]:
        norm = self.normalize(sample.values)
        mean_v = statistics.mean(norm) if norm else 0.0
        std_v = statistics.stdev(norm) if len(norm) > 1 else 0.0
        energy = self.pairwise_energy(norm)
        self.history.append(mean_v)
        return {
            "count": float(sample.count()),
            "total": round(sample.total(), 4),
            "mean": round(mean_v, 4),
            "stdev": round(std_v, 4),
            "energy": energy,
        }


def build_default_samples() -> List[MetricSample]:
    s1 = MetricSample(label="alpha", values=[1.0, 2.0, 3.0, 4.0, 5.0])
    s2 = MetricSample(label="beta", values=[2.0, 4.0, 6.0, 8.0, 10.0])
    s3 = MetricSample(label="gamma", values=[5.0, 5.0, 5.0, 5.0])
    s4 = MetricSample(label="delta", values=[3.0, 6.0, 9.0, 12.0])
    return [s1, s2, s3, s4]


def compute_checksum(samples: List[MetricSample]) -> float:
    checksum = 0.0
    for sample in samples:
        checksum += sample.total()
    return round(checksum, 4)


def format_report(results: List[Dict[str, float]]) -> str:
    lines: List[str] = []
    for idx in range(len(results)):
        item = results[idx]
        lines.append(
            f"sample_{idx}: count={int(item['count'])} total={item['total']} mean={item['mean']} energy={item['energy']}"
        )
    return "\\n".join(lines)


def run_pipeline() -> str:
    processor = TelemetryProcessor(scale=10.0)
    samples = build_default_samples()
    reports: List[Dict[str, float]] = []
    for i in range(len(samples)):
        reports.append(processor.summarize(samples[i]))
    output = format_report(reports)
    return output


def verify_invariants() -> bool:
    proc = TelemetryProcessor(scale=2.0)
    sample = MetricSample(label="check", values=[1.0, 3.0])
    res = proc.summarize(sample)
    return res["count"] == 2.0 and res["total"] == 4.0


if __name__ == "__main__":
    assert verify_invariants()
    report_text = run_pipeline()
    print(report_text)
'''


def test_completeness_rejects_omissions_and_truncation():
    assert len(LARGE_PYTHON_PROGRAM.splitlines()) >= 100

    # Placeholder omission
    bad_placeholder = "import math\n# remaining code unchanged\ndef run_pipeline():\n    pass\n"
    r1 = verify_code_completeness(LARGE_PYTHON_PROGRAM, bad_placeholder, "python")
    assert r1.is_complete is False
    assert any("placeholder" in i.lower() or "missing" in i.lower() for i in r1.issues)

    # Provider truncation flag
    r2 = verify_code_completeness(LARGE_PYTHON_PROGRAM, LARGE_PYTHON_PROGRAM, "python", truncated_by_provider=True)
    assert r2.is_complete is False
    assert any("truncation" in i.lower() for i in r2.issues)


def test_100_line_program_humanize_and_optimize_complete():
    orig_parsed = parse_source(LARGE_PYTHON_PROGRAM, "python")
    assert orig_parsed.parse_success is True
    assert len(orig_parsed.classes) == 2

    for provider in ("groq", "gemini"):
        h_res = client.post(
            "/api/v1/humanize",
            json={
                "code": LARGE_PYTHON_PROGRAM,
                "language": "python",
                "mode": "clean_readable",
                "provider": provider,
            },
        )
        assert h_res.status_code == 200, f"{provider} humanize failed: {h_res.text}"
        h_body = h_res.json()
        assert h_body["completeness_verified"] is True
        assert h_body["syntax_valid"] is True
        h_parsed = parse_source(h_body["transformed_code"], "python")
        assert {c.name for c in h_parsed.classes} == {"MetricSample", "TelemetryProcessor"}
        assert "if __name__" in h_body["transformed_code"]

        o_res = client.post(
            "/api/v1/optimize",
            json={
                "code": LARGE_PYTHON_PROGRAM,
                "language": "python",
                "provider": provider,
            },
        )
        assert o_res.status_code == 200, f"{provider} optimize failed: {o_res.text}"
        o_body = o_res.json()
        assert o_body["completeness_verified"] is True
        assert o_body["validation"] is not None
        assert o_body["validation"]["behavioral_comparison"] == "equivalent_on_tested_inputs"
