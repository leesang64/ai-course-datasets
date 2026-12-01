"""Original educational next-token model; not a pretrained LLM or RAG system."""
# %% 셀 1 도구와 작업 폴더
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

# %% 셀 2 교육용 문장과 다음 토큰 자료
# 직접 작성한 여덟 문장입니다. 외부 수집 자료가 아닙니다.
corpus = [
    "the cat likes milk", "the dog likes food",
    "the cat drinks water", "the dog drinks water",
    "the bird likes seeds", "the bird drinks water",
    "the cat likes food", "the dog likes milk",
]
vocab = sorted(set(" ".join(corpus).split()) | {"<BOS>", "<EOS>"})
to_id = {word: i for i, word in enumerate(vocab)}
pairs = []
for sentence in corpus:
    ids = [to_id[w] for w in ["<BOS>"] + sentence.split() + ["<EOS>"]]
    pairs.extend(zip(ids[:-1], ids[1:]))
x, y = np.array(pairs).T
V = len(vocab)
print(json.dumps({"sentences":len(corpus), "vocab":V, "pairs":len(x)}))

# %% 셀 3 확률과 손실 및 기울기 검산
# 현재 토큰의 행을 선택하고 다음 토큰 확률을 계산합니다.
def softmax(logits):
    stable = logits - logits.max(axis=1, keepdims=True)
    exp = np.exp(stable)
    return exp / exp.sum(axis=1, keepdims=True)

def loss_and_grad(weights):
    probs = softmax(weights[x])
    loss = -np.log(probs[np.arange(len(y)), y]).mean()
    residual = probs.copy()
    residual[np.arange(len(y)), y] -= 1
    grad = np.zeros_like(weights)
    np.add.at(grad, x, residual / len(y))
    return float(loss), grad

W = np.zeros((V, V), dtype=float)
row, col = to_id["likes"], to_id["milk"]
epsilon = 1e-5
plus, minus = W.copy(), W.copy()
plus[row, col] += epsilon
minus[row, col] -= epsilon
numeric = (loss_and_grad(plus)[0] - loss_and_grad(minus)[0]) / (2 * epsilon)
analytic = loss_and_grad(W)[1][row, col]
assert abs(numeric - analytic) < 1e-8
print("gradient_absolute_error =", abs(numeric - analytic))

# %% 셀 4 실제 학습과 가중치 저장 및 복원
history = []
for step in range(401):
    loss, grad = loss_and_grad(W)
    history.append(loss)
    if step < 400:
        W -= 3.0 * grad
assert history[-1] < history[0]
np.savez(OUT / "bigram_weights.npz", weights=W, vocab=np.array(vocab))
with np.load(OUT / "bigram_weights.npz", allow_pickle=False) as saved:
    restored = saved["weights"].copy()
    assert saved["vocab"].tolist() == vocab
assert restored.shape == (V, V)
assert np.array_equal(restored, W)
print("training_loss_initial_final =", history[0], history[-1])

# %% 셀 5 한 토큰씩 실제 생성
# 같은 시드와 가중치에서는 같은 표본을 생성합니다.
def generate(weights, seed):
    rng = np.random.default_rng(seed)
    token = to_id["<BOS>"]
    words = []
    for _ in range(8):
        probs = softmax(weights[[token]])[0]
        token = int(rng.choice(V, p=probs))
        if token == to_id["<EOS>"]:
            return " ".join(words), "EOS"
        words.append(vocab[token])
    return " ".join(words), "max_tokens"

samples = [generate(restored, seed) for seed in range(5)]
assert generate(restored, 0) == generate(W, 0)
print(json.dumps(samples, ensure_ascii=False))

# %% 셀 6 실제 학습 곡선과 확률 그림
next_probs = softmax(restored[[to_id["likes"]]])[0]
order = np.argsort(-next_probs)[:5]
fig, axes = plt.subplots(1, 2, figsize=(7, 3.2))
axes[0].plot(history, color="black")
axes[0].set(xlabel="Update", ylabel="Training cross entropy")
axes[1].bar([vocab[i] for i in order], next_probs[order], color="white", edgecolor="black", hatch="//")
axes[1].set(xlabel="Next token after likes", ylabel="Probability", ylim=(0, 1))
fig.tight_layout()
fig.savefig(OUT / "bigram_results.png", dpi=400)
fig.savefig(OUT / "bigram_results.svg")
plt.close(fig)
result = {"sentences":corpus, "vocabulary":vocab, "pairs":len(x),
          "gradient_error":abs(numeric-analytic), "training_loss":history,
          "samples":samples, "next_token_probs":dict(zip(vocab, map(float,next_probs)))}
(OUT / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
