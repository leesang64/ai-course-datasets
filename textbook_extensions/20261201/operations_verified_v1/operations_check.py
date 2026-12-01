"""셀을 순서대로 실행합니다. 기존 모델을 재학습하지 않습니다."""
# %% 셀 1 도구 가져오기
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from concurrent.futures import ThreadPoolExecutor
import subprocess
import atexit
import sys
import os
import secrets
import json
import time
import hashlib
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from IPython.display import Image, display
HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

# %% 셀 2 기존 모델과 비교 입력
model_path = HERE / "artifacts/local_model.joblib"
manifest = json.loads((HERE / "artifacts/model_manifest.json").read_text())
model_sha = hashlib.sha256(model_path.read_bytes()).hexdigest()
assert model_sha == manifest["sha256"]
model = joblib.load(model_path)  # 직접 만든 출처 확인 파일만 읽습니다.
frame = pd.read_csv(HERE / "data/serving.csv")
columns = manifest["columns"]
sample = frame.iloc[:2][columns].to_dict(orient="records")
direct = model.predict(pd.DataFrame(sample, columns=columns))
print({"model_sha256": model_sha, "input_shape": [2, 3], "output_shape": list(direct.shape), "refit": False})

# %% 셀 3 인증값과 자식 서버 시작 함수
# 인증값은 실행할 때 만들고 출력하거나 파일로 저장하지 않습니다.
token = secrets.token_urlsafe(24)
child_env = os.environ.copy()
child_env["TEXTBOOK_DEMO_TOKEN"] = token
child_env.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
def start_server(tag):
    ready = OUT / (tag + "_ready.json")
    ready.unlink(missing_ok=True)
    log = OUT / (tag + "_requests.jsonl")
    log.unlink(missing_ok=True)
    process = subprocess.Popen(
        [sys.executable, str(HERE / "service.py"), "--ready", str(ready), "--log", str(log)],
        env=child_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("Server exited before readiness")
        if ready.exists():
            state = json.loads(ready.read_text())
            return process, state, "http://127.0.0.1:" + str(state["port"]), log
        time.sleep(0.05)
    process.terminate()
    process.wait(timeout=5)
    raise RuntimeError("Readiness timeout")
def stop_server(process):
    process.terminate()  # 이 실습이 시작한 자식 프로세스만 종료합니다.
    process.wait(timeout=5)
process, first, base, log_path = start_server("first")
atexit.register(lambda: stop_server(process) if process.poll() is None else None)

# %% 셀 4 요청 함수와 상태 확인
def request(base, payload=None, auth=None, path="/predict", method="POST", raw=None):
    headers = {"Content-Type": "application/json"}
    if auth is not None:
        headers["Authorization"] = "Bearer " + auth
    data = raw if raw is not None else (json.dumps(payload).encode() if method == "POST" else None)
    req = Request(base + path, data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)
status, health = request(base, path="/health", method="GET")
assert status == 200 and health["model_sha256"] == model_sha
print({"ready": health["ready"], "child_pid": first["pid"], "parent_pid": os.getpid(), "separate_process": first["pid"] != os.getpid()})

# %% 셀 5 인증과 입력 오류 검사
checks = []
for name, payload, auth, path, raw, expected in [
    ("valid", {"rows": sample}, token, "/predict", None, 200),
    ("missing_auth", {"rows": sample}, None, "/predict", None, 401),
    ("wrong_auth", {"rows": sample}, "invalid-example", "/predict", None, 401),
    ("missing_column", {"rows": [{"x0": 1}]}, token, "/predict", None, 400),
    ("invalid_json", None, token, "/predict", b"{broken", 400),
    ("unknown_path", {"rows": sample}, token, "/other", None, 404),
]:
    status, reply = request(base, payload, auth, path, raw=raw)
    assert status == expected, name
    if name == "valid":
        assert np.allclose(reply["predictions"], direct, rtol=0, atol=1e-12)
    checks.append({"case": name, "status": status})
assert request(base, path="/metrics", method="GET")[0] == 401
print(checks)

# %% 셀 6 동시 요청과 모니터링 대조
def concurrent_request(index):
    status, reply = request(base, {"rows": sample}, token)
    diff = float(np.max(np.abs(np.array(reply["predictions"]) - direct)))
    return {"index": index, "status": status, "max_abs_diff": diff}
with ThreadPoolExecutor(max_workers=4) as pool:
    concurrent_rows = list(pool.map(concurrent_request, range(12)))
assert all(r["status"] == 200 and r["max_abs_diff"] < 1e-12 for r in concurrent_rows)
status, metrics = request(base, auth=token, path="/metrics", method="GET")
assert status == 200 and metrics["post_requests"] == 18
assert metrics["status_counts"] == {"200": 13, "401": 2, "400": 2, "404": 1}
logs = [json.loads(line) for line in log_path.read_text().splitlines()]
assert len(logs) == metrics["log_rows"] == 18
assert token not in log_path.read_text()
print({"concurrent_requests": 12, "client_workers": 4, "max_abs_diff": max(r["max_abs_diff"] for r in concurrent_rows), "metrics": metrics})

# %% 셀 7 종료와 같은 모델 재시작
stop_server(process)
outage_observed = False
try:
    request(base, path="/health", method="GET")
except (URLError, ConnectionError, TimeoutError):
    outage_observed = True
assert outage_observed
process2, second, base2, log2 = start_server("second")
atexit.register(lambda: stop_server(process2) if process2.poll() is None else None)
try:
    assert second["boot_id"] != first["boot_id"]
    status, reply = request(base2, {"rows": sample}, token)
    assert status == 200 and reply["model_sha256"] == model_sha
    restart_diff = float(np.max(np.abs(np.array(reply["predictions"]) - direct)))
    assert restart_diff < 1e-12
finally:
    stop_server(process2)
assert process.poll() is not None and process2.poll() is not None
print({"outage_observed": outage_observed, "new_boot_id": second["boot_id"] != first["boot_id"], "model_hash_unchanged": True, "restart_max_abs_diff": restart_diff, "children_stopped": True})

# %% 셀 8 기록과 실제 상태 그래프
result = {"scope": "loopback child-process teaching server only", "model_sha256": model_sha,
          "training_performed": False, "checks": checks, "concurrent": concurrent_rows,
          "metrics": metrics, "outage_observed": outage_observed,
          "first_pid": first["pid"], "second_pid": second["pid"],
          "new_boot_id": first["boot_id"] != second["boot_id"],
          "restart_max_abs_diff": restart_diff, "children_stopped": True}
(OUT / "operations.json").write_text(json.dumps(result, indent=2))
fig, axes = plt.subplots(1, 2, figsize=(8, 3.4))
codes = ["200", "400", "401", "404"]
axes[0].bar(codes, [metrics["status_counts"][c] for c in codes], color="white", edgecolor="black", hatch=["/", ".", "xx", "--"])
axes[0].set(xlabel="POST response status", ylabel="Actual request count")
axes[1].plot([x["request_number"] for x in logs], [x["elapsed_ms"] for x in logs], "ko-", markersize=3)
axes[1].set(xlabel="Logged request order", ylabel="Server handling time (ms)")
fig.tight_layout()
fig.savefig(OUT / "operations.png", dpi=600)
fig.savefig(OUT / "operations.svg")
plt.close(fig)
display(Image(filename=str(OUT / "operations.png")))
