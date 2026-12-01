"""고정한 교육용 사례의 검색 유무 응답 비교. CPU에서 셀 순서대로 실행합니다."""
# %% 셀 1 도구와 실행 조건
from pathlib import Path
import os
import json
import time
import hashlib
import numpy as np
import torch
import transformers
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from huggingface_hub import snapshot_download
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from IPython.display import Image, display
torch.manual_seed(42)
torch.set_num_threads(2)
HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)
print({"torch": torch.__version__, "transformers": transformers.__version__, "device": "cpu"})

# %% 셀 2 직접 작성한 문서와 질문
# 가상의 수업 규정입니다. 실제 기관의 시간이나 대여 정책이 아닙니다.
documents = json.loads((HERE / "documents.json").read_text(encoding="utf-8"))
cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
assert len(documents) == len(cases) == 3
print(json.dumps({"documents": documents, "cases": cases}, ensure_ascii=False, indent=2))

# %% 셀 3 고정한 사전학습 모델 읽기
MODEL_ID = "google/flan-t5-small"
REVISION = "0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab"
MODEL_DIR = Path(os.environ.get("TEXTBOOK_MODEL_DIR", str(HERE / "model_cache")))
# 첫 실행은 공식 모델 파일을 내려받으므로 인터넷과 저장 공간이 필요합니다.
if not (MODEL_DIR / "model.safetensors").exists():
    snapshot_download(
        MODEL_ID, revision=REVISION, local_dir=MODEL_DIR,
        allow_patterns=["*.json", "*.model", "model.safetensors", "README.md"],
    )
# 원격 Python 코드는 허용하지 않고 받은 파일만 사용합니다.
tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True, trust_remote_code=False)
model = AutoModelForSeq2SeqLM.from_pretrained(
    MODEL_DIR, local_files_only=True, trust_remote_code=False, use_safetensors=True
).to("cpu").eval()
print({"model_id": MODEL_ID, "revision": REVISION, "parameters": sum(p.numel() for p in model.parameters())})

# %% 셀 4 문서 검색과 기준값
# 빈도가 높은 일반 영어 단어를 제외하고 문서별 단어 가중치를 계산합니다.
vectorizer = TfidfVectorizer(stop_words="english")
matrix = vectorizer.fit_transform([d["text"] for d in documents])
THRESHOLD = 0.1
def retrieve(question):
    query = vectorizer.transform([question])
    scores = cosine_similarity(query, matrix).ravel()
    best = int(np.argsort(-scores, kind="stable")[0])
    return documents[best], float(scores[best])
print({"document_matrix_shape": list(matrix.shape), "threshold": THRESHOLD})

# %% 셀 5 생성 함수와 실제 텐서 형태
def generate_answer(prompt):
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=256)
    start = time.perf_counter()
    with torch.inference_mode():
        output = model.generate(**inputs, do_sample=False, num_beams=1, max_new_tokens=32)
    return {
        "answer": tokenizer.decode(output[0], skip_special_tokens=True),
        "input_ids_shape": list(inputs["input_ids"].shape),
        "output_ids_shape": list(output.shape),
        "elapsed_seconds": time.perf_counter() - start,
    }

# %% 셀 6 검색 없는 응답과 근거를 준 응답
rows = []
for case in cases:
    question = case["question"]
    baseline_prompt = f"Answer the question.\nQuestion: {question}\nAnswer:"
    baseline = generate_answer(baseline_prompt)
    doc, score = retrieve(question)
    supported = score >= THRESHOLD
    if supported:
        grounded_prompt = (
            "Read the context and answer the question. "
            "If the context does not give the answer, answer NOT_FOUND.\n"
            f"Context: [{doc['id']}] {doc['text']}\nQuestion: {question}\nAnswer:"
        )
        grounded = generate_answer(grounded_prompt)
        source_id = doc["id"]
    else:
        # NOT_FOUND는 검색 기준 미달 시 프로그램이 반환합니다. 모델 응답이 아닙니다.
        grounded_prompt = None
        grounded = {"answer": "NOT_FOUND", "model_called": False}
        source_id = None
    rows.append({
        **case, "retrieved_id": doc["id"], "retrieval_score": score,
        "supported": supported, "source_id": source_id,
        "baseline_prompt": baseline_prompt, "grounded_prompt": grounded_prompt,
        "baseline": baseline, "grounded": grounded,
    })
print(json.dumps(rows, ensure_ascii=False, indent=2))

# %% 셀 7 관측값 대조와 기록
# 미리 정한 정답 문자열 포함 여부입니다. 자동 사실성 판정이나 일반 성능 지표가 아닙니다.
for row in rows:
    for mode in ["baseline", "grounded"]:
        answer = row[mode]["answer"].lower()
        row[mode]["accepted_phrase_present"] = any(a.lower() in answer for a in row["accepted"])
    row["retrieved_expected_document"] = row["source_id"] == row["expected_doc"]
assert rows[2]["source_id"] is None
assert rows[2]["grounded"]["model_called"] is False
manifest = []
for name in ["config.json", "model.safetensors", "tokenizer.json"]:
    path = MODEL_DIR / name
    manifest.append({"file_name": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size})
record = {"model_id": MODEL_ID, "revision": REVISION, "device": "cpu", "seed": 42,
          "training_performed": False, "threshold": THRESHOLD, "rows": rows,
          "model_files": manifest, "versions": {"torch": torch.__version__, "transformers": transformers.__version__}}
(OUT / "responses.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
print({"case_count": len(rows), "model_calls": 5, "training_performed": False})

# %% 셀 8 실제 검색값과 응답 대조 그림
fig, axes = plt.subplots(1, 2, figsize=(8, 3.6))
axes[0].bar([r["id"] for r in rows], [r["retrieval_score"] for r in rows], color="white", edgecolor="black")
axes[0].axhline(THRESHOLD, color="black", linestyle="--", label="Threshold 0.1")
axes[0].set(xlabel="Fixed teaching case", ylabel="TF-IDF cosine similarity", ylim=(0, 1))
axes[0].legend(fontsize=8)
known = [r for r in rows if r["expected_doc"] is not None]
counts = [sum(r[m]["accepted_phrase_present"] for r in known) for m in ["baseline", "grounded"]]
axes[1].bar(["No context", "With evidence"], counts, color="white", edgecolor="black", hatch=["/", "xx"])
axes[1].set(ylabel="Expected phrase found (2 cases)", ylim=(0, 2.4), yticks=[0, 1, 2])
for i, value in enumerate(counts):
    axes[1].text(i, value + 0.06, str(value), ha="center")
fig.tight_layout()
fig.savefig(OUT / "grounding_results.png", dpi=600)
fig.savefig(OUT / "grounding_results.svg")
plt.close(fig)
display(Image(filename=str(OUT / "grounding_results.png")))

# %% 셀 9 문서 표식만 제외하는 단일 변경 비교
# 첫 비교 결과는 responses.json에 보존합니다. 질문과 문서 내용은 바꾸지 않습니다.
ablation = []
for row in rows:
    if not row["supported"]:
        continue
    marker = f"[{row['source_id']}] "
    assert row["grounded_prompt"].count(marker) == 1
    plain_prompt = row["grounded_prompt"].replace(marker, "", 1)
    plain = generate_answer(plain_prompt)
    plain["accepted_phrase_present"] = any(a.lower() in plain["answer"].lower() for a in row["accepted"])
    ablation.append({"case_id": row["id"], "source_id": row["source_id"],
                     "tagged_answer": row["grounded"]["answer"], "plain_prompt": plain_prompt,
                     "plain": plain, "only_removed_marker": marker})
(OUT / "ablation.json").write_text(json.dumps(ablation, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(ablation, ensure_ascii=False, indent=2))
# 세 조건의 막대는 같은 두 교육용 사례에서 얻은 관측 개수입니다.
fig, ax = plt.subplots(figsize=(6.2, 3.2))
values = [sum(r["baseline"]["accepted_phrase_present"] for r in known),
          sum(r["grounded"]["accepted_phrase_present"] for r in known),
          sum(r["plain"]["accepted_phrase_present"] for r in ablation)]
ax.bar(["No context", "Context with ID", "Context without ID"], values,
       color="white", edgecolor="black", hatch=["/", "..", "xx"])
ax.set(ylabel="Expected phrase found (2 teaching cases)", ylim=(0, 2.4), yticks=[0, 1, 2])
for i, value in enumerate(values):
    ax.text(i, value + 0.06, str(value), ha="center")
fig.tight_layout()
fig.savefig(OUT / "ablation_results.png", dpi=600)
fig.savefig(OUT / "ablation_results.svg")
plt.close(fig)
display(Image(filename=str(OUT / "ablation_results.png")))
