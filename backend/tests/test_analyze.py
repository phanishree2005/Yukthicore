from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_analyze_python_code():
    sample = '''
# Initialize variable
data = [1, 2, 3]
def compute(items):
    # Loop through items
    for i in range(len(items)):
        for j in range(len(items)):
            x = items[i] + items[j]
    return 42
    unreachable = 1
'''
    res = client.post("/api/v1/analyze", json={"code": sample, "language": "auto"})
    assert res.status_code == 200
    body = res.json()
    assert body["detected_language"] == "python"
    assert body["structure"]["parse_success"] is True
    assert len(body["structure"]["functions"]) == 1
    assert body["intelligence"]["nested_loop_count"] >= 1
    titles = [f["title"] for f in body["intelligence"]["findings"]]
    assert any("Nested loop" in t for t in titles)
    assert any("Unreachable code" in t for t in titles)
    assert body["ai_patterns"]["heuristic_indicator_level"] in ("moderate", "elevated")
    assert "NOT proof of AI authorship" in body["ai_patterns"]["disclaimer"]


def test_analyze_python_syntax_error_does_not_invent_findings():
    bad_code = "def broken(:\n    pass\n"
    res = client.post("/api/v1/analyze", json={"code": bad_code, "language": "python"})
    assert res.status_code == 200
    body = res.json()
    assert body["structure"]["parse_success"] is False
    assert len(body["structure"]["syntax_errors"]) >= 1
    assert body["intelligence"]["status"] == "parse_error"
    assert body["intelligence"]["findings"] == []


def test_analyze_cpp_and_cuda_detection():
    cuda_code = '''
__global__ void vecAdd(const float* a, const float* b, float* c, int n) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx < n) {
        c[idx] = a[idx] + b[idx];
    }
}
int main() {
    vecAdd<<<1, 256>>>(nullptr, nullptr, nullptr, 256);
    return 0;
}
'''
    res = client.post("/api/v1/analyze", json={"code": cuda_code, "language": "auto"})
    assert res.status_code == 200
    body = res.json()
    assert body["detected_language"] == "cuda"
    assert body["structure"]["parse_success"] is True
    assert len(body["structure"]["functions"]) >= 2
