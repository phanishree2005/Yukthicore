from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_benchmark_python_real_measurement():
    orig = "total = sum(i * i for i in range(5000))\n"
    opt = "total = 5000 * (5000 - 1) * (2 * 5000 - 1) // 6\n"
    res = client.post(
        "/api/v1/benchmark/run",
        json={"original_code": orig, "optimized_code": opt, "language": "python", "iterations": 3},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["is_sample_data"] is False
    assert body["original"]["success"] is True
    assert len(body["original"]["runs_ms"]) == 3
    assert body["original"]["mean_ms"] > 0
    assert body["optimized"]["success"] is True


def test_gpu_static_cuda_analysis():
    cuda_code = '''
__global__ void badKernel(float* out, int stride, int n) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (threadIdx.x % 2 == 0) {
        __syncthreads();
    }
    out[idx * stride] = 1.0f;
}
int main() {
    for (int i = 0; i < 4; ++i) {
        cudaMemcpy(nullptr, nullptr, 16, cudaMemcpyHostToDevice);
    }
    badKernel<<<10, 100>>>(nullptr, 4, 1000);
    return 0;
}
'''
    res = client.post("/api/v1/gpu/analyze", json={"code": cuda_code})
    assert res.status_code == 200
    body = res.json()
    assert len(body["kernels"]) == 1
    assert body["kernels"][0]["name"] == "badKernel"
    cats = {f["category"] for f in body["findings"]}
    assert {"coalescing", "divergence", "launch_config", "transfer"}.issubset(cats)


def test_history_crud():
    with TestClient(app) as tc:
        create_res = tc.post(
            "/api/v1/history",
            json={
                "kind": "analyze",
                "language": "python",
                "title": "Test Analysis",
                "status": "ok",
                "summary": "Verified 1 function",
                "metrics": {"complexity": 2},
            },
        )
        assert create_res.status_code == 201
        item_id = create_res.json()["id"]

        list_res = tc.get("/api/v1/history")
        assert list_res.status_code == 200
        assert any(r["id"] == item_id for r in list_res.json())

        del_res = tc.delete(f"/api/v1/history/{item_id}")
        assert del_res.status_code == 200
