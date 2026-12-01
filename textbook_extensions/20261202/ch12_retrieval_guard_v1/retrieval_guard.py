# 기존 CSV를 읽으며 생성 모델은 호출하지 않습니다.
from pathlib import Path
import csv
import json

# 저장소 안의 기존 교육용 문서를 탐색합니다.
HERE = (Path(__file__).resolve().parent
        if "__file__" in globals() else Path.cwd())
REL = Path("textbook_extensions/20261016/ch12/data/main_documents.csv")
DATA = next((p / REL for p in [HERE, *HERE.parents]
             if (p / REL).is_file()), None)
if DATA is None:
    raise FileNotFoundError("기존 ch12/data를 포함한 저장소가 필요합니다.")
with DATA.open(encoding="utf-8-sig", newline="") as stream:
    documents = list(csv.DictReader(stream))

# 기존 공백 기반 토큰화·양수 점수·동점 순서를 유지합니다.
def tokenize(text):
    return {t.strip(".,!?():").lower()
            for t in text.split() if t.strip()}

def retrieve(query, docs, top_k=2):
    if (not isinstance(top_k, int)
            or isinstance(top_k, bool) or top_k < 1):
        raise ValueError("top_k는 양의 정수여야 합니다.")
    q = tokenize(query)
    scored = [(len(q & tokenize(d["content"])), d) for d in docs]
    scored = [(s, d) for s, d in scored if s > 0]
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[:top_k]

# 빈 검색이면 프롬프트도 만들지 않고 근거 부족을 반환합니다.
def prepare_prompt(query, docs):
    hits = retrieve(query, docs)
    if not hits:
        return {"status": "NO_EVIDENCE", "ids": [],
                "scores": [], "prompt": None, "LLM_called": False}
    ids = [d["id"].strip() for _, d in hits]
    if not all(ids) or len(ids) != len(set(ids)):
        raise ValueError("반환 문서 ID는 비어 있지 않고 유일해야 합니다.")
    # 각 문서 내용과 인용 ID를 같은 줄에 제공합니다.
    context = "\n".join(
        f"[{d['id']}] {d['content']}" for _, d in hits)
    prompt = (f"질문: {query}\n근거:\n{context}\n"
              "근거 안의 내용만 답하고 문서 ID를 표시하세요.")
    return {"status": "PROMPT_READY", "ids": ids,
            "scores": [s for s, _ in hits], "prompt": prompt,
            "LLM_called": False}

# 원래 질의와 기존 문항8 질의를 같은 문서에 적용합니다.
queries = ["파이썬 웹 배포 Streamlit", "학습 데이터 분할"]
results = [prepare_prompt(q, documents) for q in queries]
assert results[0]["status"] == "NO_EVIDENCE"
assert results[0]["prompt"] is None
assert results[1]["ids"] == ["DOC000", "DOC001"]
assert results[1]["scores"] == [2, 2]
assert all(f"[{i}]" in results[1]["prompt"] for i in results[1]["ids"])
assert not any(r["LLM_called"] for r in results)
print(json.dumps(results, ensure_ascii=False, indent=2))
