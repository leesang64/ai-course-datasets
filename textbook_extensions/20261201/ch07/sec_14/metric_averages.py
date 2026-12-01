"""Class imbalance and zero denominators; run cells in order."""
# %% 셀 1 도구 가져오기
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

# %% 셀 2 입력과 혼동행렬
# 클래스 0은 네 개, 클래스 1과 2는 각각 한 개입니다.
y_true = np.array([0, 0, 0, 0, 1, 2])
y_pred = np.zeros(6, dtype=int)
labels = [0, 1, 2]
cm = confusion_matrix(y_true, y_pred, labels=labels)
print("confusion_matrix =", cm.tolist())

# %% 셀 3 클래스별 지표와 분모 검사
# 행은 정답, 열은 예측입니다. 예측하지 않은 클래스의 정밀도 분모는 0입니다.
tp = np.diag(cm).astype(float)
fp = cm.sum(axis=0) - tp
fn = cm.sum(axis=1) - tp
def divide_or_zero(numerator, denominator):
    # 먼저 0인 출력 배열을 만듭니다. 분모가 0인 위치는 그대로 0입니다.
    output = np.zeros_like(numerator, dtype=float)
    return np.divide(
        numerator, denominator, out=output, where=denominator != 0
    )
p = divide_or_zero(tp, tp + fp)
r = divide_or_zero(tp, tp + fn)
f = divide_or_zero(2 * p * r, p + r)
expected = precision_recall_fscore_support(
    y_true, y_pred, labels=labels, zero_division=0
)
assert np.allclose(p, expected[0]) and np.allclose(r, expected[1]) and np.allclose(f, expected[2])
print("precision =", p.tolist())
print("recall =", r.tolist())
print("f1 =", f.tolist())
print("support =", expected[3].tolist())

# %% 셀 4 평균 방식 비교
scores = {}
for name in ["micro", "macro", "weighted"]:
    values = precision_recall_fscore_support(y_true, y_pred, labels=labels, average=name, zero_division=0)
    scores[name] = dict(zip(["precision", "recall", "f1"], map(float, values[:3])))
assert np.isclose(scores["micro"]["f1"], 2/3)
assert np.isclose(scores["macro"]["f1"], 4/15)
assert np.isclose(scores["weighted"]["f1"], 8/15)
print(json.dumps(scores, indent=2))

# %% 셀 5 실제 계산 결과 그림과 기록
HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)
fig, ax = plt.subplots(figsize=(6.2, 3.3))
bars = ax.bar(list(scores), [s["f1"] for s in scores.values()], color="white", edgecolor="black", hatch=["/", "..", "xx"])
for bar, value in zip(bars, [s["f1"] for s in scores.values()]):
    ax.text(bar.get_x()+bar.get_width()/2, value+0.025, f"{value:.4f}", ha="center")
ax.set(ylim=(0, 1), ylabel="F1 score", xlabel="Averaging method")
fig.tight_layout()
fig.savefig(OUT / "metric_averages.png", dpi=400)
fig.savefig(OUT / "metric_averages.svg")
plt.close(fig)
(OUT / "metric_averages.json").write_text(json.dumps({"confusion_matrix": cm.tolist(), "scores": scores}, indent=2), encoding="utf-8")
