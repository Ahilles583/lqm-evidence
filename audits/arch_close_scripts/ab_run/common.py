"""ARCH-CLOSE preregistered experiments B and A.
Protocol (frozen): review/ARCH-CLOSE-prereg-ab.md
sha256 339d9e5d9632872a5769498c6a33cf278a52827d55734f936295e0fcb8cfccb4
Input: results/gates/g8_preds.json
sha256 59fb3f4e63bf888f8bb5877a24506ed1691161501c80293b1de089a1d9956e03
Run: <venv python> run_ab.py B|A   (local, no API)
Eval corr is opened only after all choices are recorded per seed.
"""
from __future__ import annotations
import json, sys, time, hashlib, platform
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
OUT = Path(__file__).resolve().parent
PANEL = json.loads((ROOT / "results/gates/g8_preds.json").read_bytes())
TOOLS = PANEL["tools"]
COSTS = PANEL["costs"]
PAIR = ["knn", "ridge"]  # B shortlist, shipped order for ties
N_BOOT = 10000
ALPHA = 0.05
DELTA_MIN = 0.010
DEV_LOG = OUT / "deviations.log"


def log_dev(exp, seed, stage, expected, observed, reason, eval_access, action):
    line = " | ".join([
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), exp, str(seed), stage,
        str(expected), str(observed), str(reason), "eval-outcomes:" + eval_access,
        action, "rev:4da0150", "parent-assistant"])
    with open(DEV_LOG, "a") as f:
        f.write(line + "\n")


def ridge_fit(M, y, lam=1.0):
    """min ||Mw + b - y||^2 + lam*||w||^2; intercept unpenalized.
    Standardize columns by fit-row mean/population SD (SD==0 -> divisor 1)."""
    mu = M.mean(0)
    sd = M.std(0)
    sd = np.where(sd == 0.0, 1.0, sd)
    Mn = (M - mu) / sd
    n = Mn.shape[0]
    ybar = y.mean()
    A = Mn.T @ Mn + lam * np.eye(Mn.shape[1])
    w = np.linalg.solve(A, Mn.T @ (y - ybar))
    b = ybar  # centered design => intercept = mean(y)
    return mu, sd, w, b


def ridge_pred(model, M):
    mu, sd, w, b = model
    return ((M - mu) / sd) @ w + b


def fold_ids(rows, seed_key):
    """Shuffle train task IDs within family (lexicographic family order,
    original row order), one PCG64(7103) per seed; cyclic assignment to 5 folds."""
    rng = np.random.Generator(np.random.PCG64(7103))
    fams = sorted({r["fam"] for r in rows})
    folds = np.empty(len(rows), dtype=int)
    order_log = {}
    k = 0
    for fam in fams:
        idx = [i for i, r in enumerate(rows) if r["fam"] == fam]
        perm = rng.permutation(len(idx))
        shuffled = [idx[j] for j in perm]
        order_log[fam] = shuffled
        for pos, i in enumerate(shuffled):
            folds[i] = pos % 5
    return folds, order_log


def placebo_perm(n_tasks, rows, stream):
    """Permute whole task x tools V vectors within family; X, labels, rows stay."""
    fams = sorted({r["fam"] for r in rows})
    perm = np.arange(n_tasks)
    log = {}
    for fam in fams:
        idx = np.array([i for i, r in enumerate(rows) if r["fam"] == fam])
        p = stream.permutation(len(idx))
        perm[idx] = idx[p]
        log[fam] = idx[p].tolist()
    return perm, log


def oof_scores(build_feat, rows, y_by_tool, folds, fit_fn, score_fn):
    """Generic OOF: for each fold fit on others, score held-out; eval refit full train.
    build_feat(rows_subset, idxs) -> (M, ) per tool handled by caller wrappers."""
    raise NotImplementedError  # per-experiment implementations below


def strat_delta(d_by_stratum):
    """mean within seed x family, equal mean over families in seed, equal over seeds."""
    seeds = sorted(d_by_stratum)
    per_seed = []
    for s in seeds:
        fams = sorted(d_by_stratum[s])
        per_seed.append(np.mean([np.mean(d_by_stratum[s][f]) for f in fams]))
    return float(np.mean(per_seed))


def boot_ci(strata_d, m, n_boot=N_BOOT):
    """strata_d: list of (seed, fam, np.array d_i). Resample task IDs with
    replacement within each eval stratum; same indices for all arms (d stacked).
    Returns (L, U) at Bonferroni one-sided levels alpha/m."""
    rng = np.random.Generator(np.random.PCG64(7103))
    strata_d = sorted(strata_d, key=lambda t: (t[0], t[1]))
    ns = [len(t[2]) for t in strata_d]
    D = np.stack([t[2] for t in strata_d])  # (strata, n_i, m_controls)
    seeds = sorted({t[0] for t in strata_d})
    fams_of = {s: sorted({t[1] for t in strata_d if t[0] == s}) for s in seeds}
    reps = np.empty((n_boot, D.shape[2]))
    for b in range(n_boot):
        per_seed = []
        for s in seeds:
            fam_means = []
            for f in fams_of[s]:
                si = next(i for i, t in enumerate(strata_d) if t[0] == s and t[1] == f)
                idx = rng.integers(0, ns[si], size=ns[si])
                fam_means.append(D[si][idx].mean(0))
            per_seed.append(np.mean(fam_means, axis=0))
        reps[b] = np.mean(per_seed, axis=0)
    lo_q = 100 * (ALPHA / m)
    hi_q = 100 * (1 - ALPHA / m)
    L = np.percentile(reps, lo_q, axis=0, method="linear")
    U = np.percentile(reps, hi_q, axis=0, method="linear")
    return L, U


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


ENV = {
    "python": sys.version.split()[0], "platform": platform.platform(),
    "numpy": np.__version__,
    "git_rev": "4da01504b413f8c35032222b09d7f05e1c7b400b",
    "prereg_sha256": sha(ROOT / "review/ARCH-CLOSE-prereg-ab.md"),
    "panel_sha256": sha(ROOT / "results/gates/g8_preds.json"),
    "g8_verifiers_sha256": sha(ROOT / "src/g8_verifiers.py"),
}