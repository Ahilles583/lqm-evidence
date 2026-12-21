"""Parent audit: placebo-arm minus X paired contrast per stratum.

Post-hoc DESCRIPTIVE audit on already-opened eval (no new eval opening, no
threshold changes, no re-choices). Reads the shipped per-task cache
(cache_{S}_seed{n}_d.npz: d_X, d_placebo, clusters) and frozen choices.

CORRECTION (glm-5.4 integration critic I1, parent-verified 2026-12-18):
contrast per task = d_X - d_placebo = (corr_XV - corr_X) - (corr_XV - corr_pl)
= corr(placebo-arm) - corr(X). XV CANCELS, not X. This measures whether the
permuted-verifier arm adds anything over the no-verifier arm; it is NOT the
XV-vs-placebo contrast. The true XV-minus-placebo contrast is the
pre-registered d_placebo = corr(XV) - corr(placebo) in r1_result.json, whose
Bonferroni lower bound is > 0 on S1/S3/S4 (a small placebo-specific gain,
still below delta_min = 0.010). Earlier versions of this file mislabelled the
contrast as "XV-minus-placebo"; the numbers were always placebo-minus-X.

Cluster-balanced mean; cluster bootstrap, frozen RNG seed 7103, n_boot=10000,
two-sided 95% percentile CI (descriptive; NOT part of the m=8 family).
Also reports choice-overlap shares.

B03 (user decision 2026-12-19): S2 is excluded from the public delivery
(FRED Terms §II ML-training prohibition). The loop therefore covers
S1/S3/S4 only; a top-level not_shipped descriptor marks the omission.
The historical S2 block remains in the local pre-B03 JSON backup and
is cited in the papers as an underpowered descriptor.
"""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
N_BOOT = 10000
out = {"kind": "descriptive-post-hoc", "rng_seed": 7103, "n_boot": N_BOOT,
       "contrast_definition": "placebo-arm minus X = d_X - d_placebo = corr(placebo) - corr(X); XV cancels. NOT XV-minus-placebo (that is the pre-registered d_placebo in r1_result.json).",
       "ci": "two-sided 95% percentile, cluster bootstrap (equal cluster weight) per seed, endpoints averaged over seeds 0/1/2 (seed effect not resampled)",
       "ci_method": "seed-mean of per-seed endpoint pairs (NOT seed-pooled); distinct from the seed-pooled cluster-bootstrap CIs of the pre-registered contrasts in r1_result.json",
       "source": "data/r1/cache_{S}_seed{n}_d.npz + results/r1/r1_choices_{S}_seed{n}.json",
       "not_shipped": {"S2": "S2 (macro, FRED-derived) is NOT SHIPPED in the public delivery (user decision 2026-12-19, DEEP-VERIFY B03): FRED Terms §II prohibits ML-training use; historical S2 numbers remain cited in the papers as an underpowered descriptor (INCONCLUSIVE) and are not recomputable from this archive."},
       "strata": {}}

for s in ["S1", "S3", "S4"]:  # B03: S2 excluded from public delivery
    per_seed = {}
    ncl = None
    for seed in [0, 1, 2]:
        z = np.load(ROOT / "data" / "r1" / f"cache_{s}_seed{seed}_d.npz")
        contrast = z["d_X"] - z["d_placebo"]
        clusters = z["clusters"]
        rec = json.load(open(ROOT / "results" / "r1" / f"r1_choices_{s}_seed{seed}.json"))
        ch = rec["choices"]
        n = len(contrast)
        by = {}
        for i in range(n):
            by.setdefault(str(clusters[i]), []).append(contrast[i])
        keys = sorted(by)
        arrs = [np.array(by[k]) for k in keys]
        nmax = max(len(a) for a in arrs)
        M = np.zeros((len(arrs), nmax)); K = np.zeros((len(arrs), nmax))
        for i, a in enumerate(arrs):
            M[i, :len(a)] = a; K[i, :len(a)] = 1.0
        point = float(np.mean([a.mean() for a in arrs]))
        rng = np.random.Generator(np.random.PCG64(7103))
        reps = np.empty(N_BOOT)
        for b in range(N_BOOT):
            idx = rng.integers(0, len(arrs), size=len(arrs))
            Mb, Kb = M[idx], K[idx]
            cm = (Mb * Kb).sum(axis=1) / Kb.sum(axis=1)
            reps[b] = cm.mean()
        lo, hi = np.percentile(reps, [2.5, 97.5])
        same_xv_pl = float(np.mean([ch["XV"][i] == ch["placebo"][i] for i in range(n)]))
        same_x_pl = float(np.mean([ch["X"][i] == ch["placebo"][i] for i in range(n)]))
        per_seed[str(seed)] = {"delta": point, "ci_lo": float(lo), "ci_hi": float(hi),
                               "share_XV_eq_placebo": same_xv_pl,
                               "share_X_eq_placebo": same_x_pl}
        ncl = len(keys)
        print(s, seed, f"contrast={point:+.5f} CI=[{lo:+.5f},{hi:+.5f}] "
              f"XV==pl {same_xv_pl:.1%} X==pl {same_x_pl:.1%}", flush=True)
    agg = {k: float(np.mean([per_seed[str(sd)][k] for sd in [0, 1, 2]]))
           for k in ["delta", "ci_lo", "ci_hi", "share_XV_eq_placebo", "share_X_eq_placebo"]}
    out["strata"][s] = {"per_seed": per_seed, "seed_mean": agg, "n_clusters": ncl}

p = ROOT / "audits" / "parent_r1_placebo_minus_x.json"
json.dump(out, open(p, "w"), indent=1)
print("saved", p)