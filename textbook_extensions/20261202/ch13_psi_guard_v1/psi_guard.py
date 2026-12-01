# 유효한 일차원 수치 관측만 받아 PSI를 계산합니다.
import numpy as np

def psi_checked(reference, current, bins=10, eps=1e-6):
    # 배열 변환 후 형태·크기·비유한 값을 먼저 검사합니다.
    ref = np.asarray(reference, dtype=float)
    cur = np.asarray(current, dtype=float)
    for name, values in [("reference", ref), ("current", cur)]:
        if values.ndim != 1 or values.size == 0:
            raise ValueError(name + ": 비어 있지 않은 1차원 필요")
        if not np.isfinite(values).all():
            raise ValueError(name + ": NaN·무한대는 허용하지 않음")
    # bool은 int의 하위형이므로 따로 거릅니다.
    if (isinstance(bins, bool) or not isinstance(bins, int)
            or bins < 2):
        raise ValueError("bins는 2 이상의 정수여야 합니다.")
    if not np.isfinite(eps) or not 0 < eps < 1 / bins:
        raise ValueError("eps는 0보다 크고 1/bins보다 작아야 함")
    # 기준 자료에서만 분위수 경계를 만들고 중복을 거릅니다.
    edges = np.quantile(ref, np.linspace(0, 1, bins + 1))
    if not np.all(np.diff(edges) > 0):
        raise ValueError("반복 분위수 경계: 구간 정책 재설계 필요")
    edges[0], edges[-1] = -np.inf, np.inf
    ref_counts, _ = np.histogram(ref, bins=edges)
    cur_counts, _ = np.histogram(cur, bins=edges)
    # 공통 경계가 양쪽 관측을 빠짐없이 계수하는지 확인합니다.
    assert ref_counts.sum() == ref.size
    assert cur_counts.sum() == cur.size
    # 0비율 하한 보정 뒤 각각 재정규화합니다.
    p = np.maximum(ref_counts / ref.size, eps)
    q = np.maximum(cur_counts / cur.size, eps)
    p, q = p / p.sum(), q / q.sum()
    value = float(np.sum((q - p) * np.log(q / p)))
    return {"PSI": value, "ref_counts": ref_counts.tolist(),
            "cur_counts": cur_counts.tolist(),
            "ref_ratio": p.tolist(), "cur_ratio": q.tolist(),
            "bins": bins, "eps": eps,
            "interior_edges": edges[1:-1].tolist()}

# 실제 합성 입력 두 조건과 대표 오류 입력을 확인합니다.
rng = np.random.default_rng(42)
reference = rng.normal(0, 1, 3000)
current = rng.normal(.45, 1.15, 3000)
print("PSI:", psi_checked(reference, current)["PSI"])
invalid = [([], [1, 2], {}), ([1, 2], [], {}),
           ([0, np.nan], [1, 2], {}),
           ([0, 1], [0, np.inf], {}),
           ([[1, 2]], [1, 2], {}),
           ([1] * 20, [1, 2], {}),
           (list(range(30)), [1, 2], {"bins": 0}),
           (list(range(30)), [1, 2], {"eps": 0})]
rejected = 0
for ref, cur, options in invalid:
    try:
        psi_checked(ref, cur, **options)
    except ValueError:
        rejected += 1
assert rejected == 8
x = np.arange(100, dtype=float)
assert psi_checked(x, x)["PSI"] == 0
z = psi_checked(x, np.repeat(10000., 50))
assert np.isfinite(z["PSI"]) and z["PSI"] >= 0
for key in ["ref_ratio", "cur_ratio"]:
    assert min(z[key]) > 0 and np.isclose(sum(z[key]), 1)
print("오류 입력 거부:", rejected)
print("동일 분포 PSI: 0; 0빈도 보정 후 비율 합: 1")
