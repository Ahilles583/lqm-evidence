"""G53-4 S3: independent row-level bootstrap of P2-A (specialist vs joint_eq), seed-level t for joint_eq vs ridge.

Reads results/p2a/preds.json (per-row squared errors `se`, naive sq err `ny`),
recomputes rel-MSE = mean(se)/mean(ny) per config, verifies against stored relmse,
then paired row bootstrap (pooled over 3 seeds) of relMSE(specialist) - relMSE(joint_eq)
per dataset, Holm-corrected. joint_eq vs ridge compared at seed-mean level (paired t, df=2).
Own implementation, no author code reuse.
"""
import json, math, random, statistics as st
# --- portable repo root (see tools/portable_paths.py) ---
def _lqm_root():
    import os as _os
    _env = _os.environ.get("LQM_EVIDENCE_ROOT")
    if _env:
        return _os.path.abspath(_os.path.expanduser(_env))
    _cur = _os.path.dirname(_os.path.abspath(__file__))
    while True:
        if _os.path.exists(_os.path.join(_cur, "MANIFEST")) and _os.path.exists(
            _os.path.join(_cur, "Makefile")
        ):
            return _cur
        _parent = _os.path.dirname(_cur)
        if _parent == _cur:
            raise RuntimeError("LQM repo root not found (need MANIFEST + Makefile)")
        _cur = _parent


_LQM_ROOT = _lqm_root()
import os  # noqa: E402  (bootstrap guarantees os for joined paths below)
# --- end portable repo root ---


BASE = _LQM_ROOT
p = json.load(open(f"{BASE}/results/p2a/preds.json"))
fams = ["boston", "auto_price", "tecator", "strikes"]
random.seed(20261119)
N_BOOT = 5000

def relmse(rows):
    num = sum(r[0] for r in rows) / len(rows)
    den = sum(r[1] for r in rows) / len(rows)
    return num / den

def paired_boot(rows_a, rows_b, n_boot=N_BOOT):
    n = len(rows_a)
    point = relmse(rows_a) - relmse(rows_b)
    diffs = []
    for _ in range(n_boot):
        idx = [random.randrange(n) for _ in range(n)]
        ra = [rows_a[i] for i in idx]
        rb = [rows_b[i] for i in idx]
        diffs.append(relmse(ra) - relmse(rb))
    diffs.sort()
    lo, hi = diffs[int(0.025 * n_boot)], diffs[int(0.975 * n_boot)]
    if point > 0:
        pval = 2 * sum(1 for d in diffs if d <= 0) / n_boot
    else:
        pval = 2 * sum(1 for d in diffs if d >= 0) / n_boot
    return point, lo, hi, min(pval, 1.0)

def t_p(t, df=2):
    # two-sided p for t with df=2 via survival integral (numeric)
    import math
    if t < 0:
        t = -t
    # pdf C(1+t^2/df)^(-(df+1)/2)
    f = lambda x: (1 + x * x / df) ** (-(df + 1) / 2)
    # integrate tail from t to 50 numerically
    n = 20000
    a, b = t, 50.0
    h = (b - a) / n
    s = 0.5 * f(a) + 0.5 * f(b)
    for i in range(1, n):
        s += f(a + i * h)
    tail = s * h
    # normalize: full integral 0..inf = sqrt(pi*df)*Gamma(df/2)/Gamma((df+1)/2) /2 ; for df=2 = 0.5*... compute numerically
    n2 = 20000
    a2, b2 = 0.0, 50.0
    h2 = (b2 - a2) / n2
    s2 = 0.5 * f(0) + 0.5 * f(b2)
    for i in range(1, n2):
        s2 += f(a2 + i * h2 * 1.0) if False else f(a2 + i * h2)
    full = s2 * h2
    return min(1.0, 2 * tail / full)

results = {}
sizes = {}
for f in fams:
    rows_sp, rows_eq = [], []
    for s in range(3):
        cfg = p[f"{f}_s{s}"]
        sizes[f"{f}_s{s}"] = len(cfg["joint_eq"]["se"])
        rows_sp += list(zip(cfg["specialist_C"]["se"], cfg["specialist_C"]["ny"]))
        rows_eq += list(zip(cfg["joint_eq"]["se"], cfg["joint_eq"]["ny"]))
    # sanity vs stored
    for arm, key in [("specialist", "specialist_C"), ("joint_eq", "joint_eq")]:
        mine = relmse(list(zip(p[f"{f}_s0"][key]["se"], p[f"{f}_s0"][key]["ny"])))
        theirs = p[f"{f}_s0"][key]["relmse"]
        flag = "OK" if abs(mine - theirs) < 1e-6 else "MISMATCH"
        print(f"  check {f} s0 {arm}: recomputed={mine:.4f} stored={theirs:.4f} [{flag}]")
    d_sp, lo, hi, pv = paired_boot(rows_sp, rows_eq)
    # eq vs ridge at seed-mean level (paired per seed)
    eq_means = [p[f"{f}_s{s}"]["joint_eq"]["relmse"] for s in range(3)]
    rd_means = [p[f"{f}_s{s}"]["ridge"]["relmse"] for s in range(3)]
    d_r = sum(eq_means) / 3 - sum(rd_means) / 3
    sd = st.stdev([e - r for e, r in zip(eq_means, rd_means)])
    tstat = d_r / (sd / math.sqrt(3)) if sd > 0 else float("inf")
    p_r = t_p(abs(tstat)) if sd > 0 else 0.0
    results[f] = {"sp_minus_eq": {"d": d_sp, "lo": lo, "hi": hi, "p": pv},
                  "eq_minus_ridge": {"d": d_r, "t": tstat, "p": p_r}}
    print(f"{f} (n_test={sizes[f+'_s0']}): sp-eq={d_sp:+.3f} CI[{lo:+.3f},{hi:+.3f}] p={pv:.4f} | eq-ridge={d_r:+.3f} t={tstat:.2f} p={p_r:.4f}")

def holm(pvals):
    m = len(pvals)
    order = sorted(pvals, key=lambda x: x[1])
    out = {}
    for rank, (name, pv) in enumerate(order):
        out[name] = min(1.0, (m - rank) * pv)
    return out

h1 = holm([(f, results[f]["sp_minus_eq"]["p"]) for f in fams])
h2 = holm([(f, results[f]["eq_minus_ridge"]["p"]) for f in fams])
print("\nHolm p (H: specialist better than joint_eq):")
for f in fams:
    print(f"  {f}: {h1[f]:.4f} {'SIG' if h1[f]<0.05 else 'ns'}")
print("Holm p (H: joint_eq worse than ridge):")
for f in fams:
    print(f"  {f}: {h2[f]:.4f} {'SIG' if h2[f]<0.05 else 'ns'}")

json.dump({"sizes": sizes, "results": results, "holm_sp_better": h1, "holm_eq_worse": h2},
          open(f"{BASE}/audits/glm53_4_scripts/s3_p2a_bootstrap.json", "w"), indent=1)
print("\nsaved -> audits/glm53_4_scripts/s3_p2a_bootstrap.json")
