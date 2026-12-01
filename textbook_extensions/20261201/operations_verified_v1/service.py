"""루프백 전용 교육용 서버. 공개 운영 서버가 아닙니다."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from collections import Counter
import argparse
import hashlib
import json
import os
import secrets
import time
import uuid
import numpy as np
import pandas as pd
import joblib

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ready", required=True)
    parser.add_argument("--log", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / "artifacts/model_manifest.json").read_text())
    model_path = root / "artifacts/local_model.joblib"
    digest = hashlib.sha256(model_path.read_bytes()).hexdigest()
    if digest != manifest["sha256"]:
        raise RuntimeError("Model checksum mismatch")
    # 직접 만든 출처 확인 모델만 읽습니다. 해시는 안전성의 독립 증명이 아닙니다.
    model = joblib.load(model_path)
    columns = manifest["columns"]
    token = os.environ["TEXTBOOK_DEMO_TOKEN"]
    boot_id = uuid.uuid4().hex
    lock = Lock()
    counts = Counter()
    records = []
    inflight = {"active": 0, "peak": 0}
    log_path = Path(args.log)

    def validated(payload):
        rows = payload.get("rows") if isinstance(payload, dict) else None
        if not isinstance(rows, list) or not 1 <= len(rows) <= 256:
            raise ValueError("rows must contain 1..256 objects")
        if any(not isinstance(row, dict) or set(row) != set(columns) for row in rows):
            raise ValueError("exactly x0, x1, x2 required")
        if any(isinstance(v, bool) or not isinstance(v, (float, int)) for row in rows for v in row.values()):
            raise ValueError("numeric values required")
        values = pd.DataFrame(rows, columns=columns).to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError("finite values required")
        return pd.DataFrame(values, columns=columns)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # 요청 헤더·토큰·입력 자료를 로그에 남기지 않습니다.

        def authorized(self):
            supplied = self.headers.get("Authorization", "")
            return secrets.compare_digest(supplied, "Bearer " + token)

        def reply(self, status, payload):
            body = json.dumps(payload, allow_nan=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self.reply(200, {"ready": True, "boot_id": boot_id, "pid": os.getpid(), "model_sha256": digest})
            elif self.path == "/metrics":
                if not self.authorized():
                    self.reply(401, {"error": "Unauthorized"})
                    return
                with lock:
                    snapshot = {"post_requests": sum(counts.values()), "status_counts": dict(counts),
                                "log_rows": len(records), "boot_id": boot_id, "model_sha256": digest,
                                "max_inflight": inflight["peak"]}
                self.reply(200, snapshot)
            else:
                self.reply(404, {"error": "Unknown path"})

        def do_POST(self):
            start = time.perf_counter()
            with lock:
                inflight["active"] += 1
                inflight["peak"] = max(inflight["peak"], inflight["active"])
            status, payload = 200, {}
            try:
                if not self.authorized():
                    status, payload = 401, {"error": "Unauthorized"}
                elif self.path != "/predict":
                    status, payload = 404, {"error": "Unknown path"}
                else:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 100000:
                        raise ValueError("Invalid body length")
                    self.connection.settimeout(3)
                    values = validated(json.loads(self.rfile.read(length)))
                    payload = {"predictions": model.predict(values).tolist(), "model_sha256": digest}
            except (ValueError, TypeError, UnicodeDecodeError):
                status, payload = 400, {"error": "Invalid input"}
            except Exception:
                status, payload = 500, {"error": "Internal error"}
            # 공개 로그에는 상태·소요 시간·요청 순번만 기록합니다.
            with lock:
                counts[str(status)] += 1
                record = {"request_number": len(records) + 1, "status": status,
                          "elapsed_ms": 1000 * (time.perf_counter() - start), "boot_id": boot_id}
                records.append(record)
                inflight["active"] -= 1
                with log_path.open("a", encoding="utf-8") as log:
                    log.write(json.dumps(record) + "\n")
            self.reply(status, payload)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    # 포트 0은 운영체제가 빈 포트를 선택하라는 뜻입니다.
    ready = Path(args.ready)
    temporary = ready.with_suffix(".tmp")
    temporary.write_text(json.dumps({"port": server.server_port, "pid": os.getpid(), "boot_id": boot_id}))
    temporary.replace(ready)
    try:
        server.serve_forever()
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
