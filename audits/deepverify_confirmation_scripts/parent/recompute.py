"""Parent CONFIRMATION independent recompute (glm-5.4). Reads only results/r1/*.json,
audits/parent_r1_placebo_minus_x.json and data/r1/cache_S*_seed*_d.npz (derived paired
differences + cluster labels). No eval split is opened, no audit module is imported.
Run from repo root with the project venv python -B."""
import hashlib, json, math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
S = ("S1", "S2", "S3", "S4")
CTRL = ("X", "placebo")


def load(rel):
    return json.loads((ROOT / rel).read_text())


def sha(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


R = load("results/r1/r1_result.json")
H = load("audits/parent_r1_placebo_minus_x.json")
DMIN = R["delta_min"]
assert DMIN == 0.01 and R["n_boot"] == 10000
res = {"ratios": {}, "ci_upper": {}, "xv_placebo": {}, "posthoc": {}, "pairs": {},
       "bootstrap": {}, "sha": {}, "misc": {}}

# ---------- 1. per-seed deltas, ratios, CI uppers (pure JSON arithmetic) ----------
pair_err = []
mean_err = []
for s in S:
    r = R["strata"][s]
    h = H["strata"][s]
    m = r["m_bonferroni"]
    ps = {int(k): v for k, v in r["per_seed"].items()}
    assert sorted(ps) == [0, 1, 2]
    # arm delta = mean of per-seed deltas
    for c in CTRL:
        mean_seed = sum(ps[k][c] for k in range(3)) / 3
        mean_err.append(abs(mean_seed - r["delta"][c]))
    # placebo - X = d_X - d_placebo per seed; compare to H.per_seed.delta
    for k in range(3):
        mine = ps[k]["X"] - ps[k]["placebo"]
        pair_err.append(abs(mine - h["per_seed"][str(k)]["delta"]))
        res["pairs"][f"{s}/s{k}"] = mine
    # seed_mean endpoints == mean of per-seed endpoints
    lo = sum(h["per_seed"][str(k)]["ci_lo"] for k in range(3)) / 3
    hi = sum(h["per_seed"][str(k)]["ci_hi"] for k in range(3)) / 3
    dm = sum(h["per_seed"][str(k)]["delta"] for k in range(3)) / 3
    res["posthoc"][s] = {
        "delta_mean": dm, "delta_H": h["seed_mean"]["delta"],
        "ci_lo_mean": lo, "ci_lo_H": h["seed_mean"]["ci_lo"],
        "ci_hi_mean": hi, "ci_hi_H": h["seed_mean"]["ci_hi"],
        "half": (hi - lo) / 2,
        "err_delta": abs(dm - h["seed_mean"]["delta"]),
        "err_lo": abs(lo - h["seed_mean"]["ci_lo"]),
        "err_hi": abs(hi - h["seed_mean"]["ci_hi"]),
        "contains_zero": lo <= 0 <= hi,
    }
    # aggregate contrast from R vs H.seed_mean
    agg = r["delta"]["X"] - r["delta"]["placebo"]
    res["posthoc"][s]["agg_from_R"] = agg
    res["posthoc"][s]["err_agg_vs_H"] = abs(agg - h["seed_mean"]["delta"])
    # ratios (only positive deltas are meaningful multiples)
    for c in CTRL:
        d = r["delta"][c]
        res["ratios"][f"{s}/{c}"] = {"delta": d, "ratio": DMIN / d}
        res["ci_upper"][f"{s}/{c}"] = {"U": r["U"][c], "U_minus_dmin": r["U"][c] - DMIN,
                                       "above": r["U"][c] > DMIN}
    # XV - placebo (pre-registered) = delta_placebo with its L/U
    res["xv_placebo"][s] = {"delta": r["delta"]["placebo"], "L": r["L"]["placebo"],
                            "U": r["U"]["placebo"], "m": m,
                            "L_gt_0": r["L"]["placebo"] > 0}

res["max_pair_err"] = max(pair_err)
res["max_seedmean_delta_err"] = max(res["posthoc"][s]["err_delta"] for s in S)
res["max_seedmean_endpoint_err"] = max(max(res["posthoc"][s]["err_lo"], res["posthoc"][s]["err_hi"]) for s in S)
res["max_agg_vs_H_err"] = max(res["posthoc"][s]["err_agg_vs_H"] for s in S)

# ---------- 2. independent cluster bootstrap from d.npz ----------
# Per seed: cluster means with equal cluster weight; average the three seed-level
# cluster-mean vectors; resample clusters with replacement (PCG64(7103), 10000 draws,
# common index draw for both controls); percentile CI with alpha/m.
rng_seed = H["rng_seed"]
NB = H["n_boot"]
assert rng_seed == 7103 and NB == 10000
for s in S:
    r = R["strata"][s]
    m = r["m_bonferroni"]
    k = r["n_clusters"]
    cms, labels0 = [], None
    for seed in range(3):
        with np.load(ROOT / f"data/r1/cache_{s}_seed{seed}_d.npz") as f:
            lab = f["clusters"]
            dx, dp = f["d_X"], f["d_placebo"]
        assert len(dx) == len(dp) == len(lab)
        if labels0 is None:
            labels0 = lab
            keys, ix = np.unique(lab, return_inverse=True)
            assert len(keys) == k
        else:
            assert np.array_equal(lab, labels0)
        cnt = np.bincount(ix)
        cm = np.stack([np.bincount(ix, weights=a) / cnt for a in (dx, dp)])
        cms.append(cm)
        # per-seed point vs R
        for j, c in enumerate(CTRL):
            e = abs(cm[j].mean() - r["per_seed"][str(seed)][c])
            assert e < 1e-12, (s, seed, c, e)
    cm = np.mean(cms, axis=0)  # (2, k)
    ind = np.random.Generator(np.random.PCG64(rng_seed)).integers(0, k, size=(NB, k))
    q = [0.05 / m, 1 - 0.05 / m]
    res["bootstrap"][s] = {}
    for j, c in enumerate(CTRL):
        row = cm[j]
        dist = row[ind].mean(1)
        lo, hi = np.quantile(dist, q)
        point = row.mean()
        res["bootstrap"][s][c] = {
            "delta": point, "L": lo, "U": hi,
            "d_delta": abs(point - r["delta"][c]),
            "d_L": abs(lo - r["L"][c]),
            "d_U": abs(hi - r["U"][c]),
        }
res["bootstrap_max_err"] = max(
    max(v["d_delta"], v["d_L"], v["d_U"]) for s in S for v in res["bootstrap"][s].values()
)

# ---------- 3. verdict rule from protocol:81-82 ----------
for s in S:
    r = R["strata"][s]
    passed = all(r["delta"][c] >= DMIN and r["L"][c] > 0 for c in CTRL)
    assert ("PASS" if passed else "INCONCLUSIVE") == r["verdict"], s
res["misc"]["verdicts"] = {s: R["strata"][s]["verdict"] for s in S}

# ---------- 4. hashes and recheck.log ----------
res["sha"]["protocol_file"] = sha("protocols/R1-protocol.md")
res["sha"]["R.protocol_sha256"] = R["protocol_sha256"]
res["sha"]["match"] = res["sha"]["protocol_file"] == R["protocol_sha256"]
lines = (ROOT / "audits/r1_scripts/recheck.log").read_text().splitlines()
oks = [l for l in lines if l.startswith("OK ")]
res["misc"]["recheck_ok_count"] = len(oks)
res["misc"]["recheck_ok_unique"] = len(set(oks))
res["misc"]["recheck_tail"] = lines[-2:]
# expected 4 x 19 + 1 protocol-sha
by_str = {s: sum(1 for l in oks if f" {s}:" in l) for s in S}
res["misc"]["recheck_per_stratum"] = by_str
res["misc"]["recheck_protocol_sha_ok"] = sum(1 for l in oks if "protocol-sha" in l)

# ---------- 5. MANIFEST spot checks ----------
man = {}
for ln in (ROOT / "MANIFEST").read_text().splitlines():
    hsh, _, p = ln.partition("  ")
    man[p] = hsh
spot = ["protocols/R1-protocol.md", "results/r1/r1_result.json",
        "audits/parent_r1_placebo_minus_x.json", "audits/r1_scripts/recheck.log",
        "paper/P1-draft.md", "paper/P2-draft-en.md", "paper/P3-icbinb-en.md",
        "review/R1-p1-appD-en.md", "results/p1/claim_ledger.json",
        "paper/latex/p1/main.pdf", "paper/latex/p2/main.pdf", "paper/latex/p3/main.pdf"]
res["manifest"] = {}
for p in spot:
    ok = p in man and man[p] == sha(p)
    res["manifest"][p] = {"in_manifest": p in man, "ok": ok}
res["manifest_spot_ok"] = sum(v["ok"] for v in res["manifest"].values())

res["pooled"] = {c: sum(R["strata"][s]["delta"][c] for s in S) / 4 for c in CTRL}
res["pooled_R"] = R["pooled_delta_descriptive"]

(OUT / "recompute.json").write_text(json.dumps(res, indent=2) + "\n")

# ---------- print summary ----------
print("== ratios (0.010/delta) ==")
for s in ("S1", "S3", "S4"):
    print(s, "X", f'{res["ratios"][s + "/X"]["ratio"]:.6f}',
          "placebo", f'{res["ratios"][s + "/placebo"]["ratio"]:.6f}')
print("== CI upper vs 0.010 ==")
for s in S:
    for c in CTRL:
        v = res["ci_upper"][f"{s}/{c}"]
        print(s, c, f'{v["U"]:+.6f}', "above" if v["above"] else "below")
print("== XV-placebo (pre-registered delta_placebo) ==")
for s in ("S1", "S3", "S4"):
    v = res["xv_placebo"][s]
    print(s, f'{v["delta"]:+.6f} [{v["L"]:+.6f}, {v["U"]:+.6f}] L>0={v["L_gt_0"]}')
print("== posthoc placebo-X ==")
for s in S:
    v = res["posthoc"][s]
    print(s, f'{v["delta_mean"]:+.9f} [{v["ci_lo_mean"]:+.9f}, {v["ci_hi_mean"]:+.9f}]',
          f'half={v["half"]:.6f}', "zero-in" if v["contains_zero"] else "ZERO-OUT")
print("max|pair err|", res["max_pair_err"])
print("max|seed_mean delta err|", res["max_seedmean_delta_err"])
print("max|seed_mean endpoint err|", res["max_seedmean_endpoint_err"])
print("max|agg(R)-H err|", res["max_agg_vs_H_err"])
print("== bootstrap from d.npz ==")
for s in S:
    for c in CTRL:
        b = res["bootstrap"][s][c]
        print(s, c, f'd={b["delta"]:+.9f} [{b["L"]:+.9f}, {b["U"]:+.9f}]',
              f'maxerr={max(b["d_delta"], b["d_L"], b["d_U"]):.3e}')
print("bootstrap max err", f'{res["bootstrap_max_err"]:.3e}')
print("verdicts", res["misc"]["verdicts"])
print("protocol sha", res["sha"]["protocol_file"], "match", res["sha"]["match"])
print("recheck OK", res["misc"]["recheck_ok_count"], "unique", res["misc"]["recheck_ok_unique"],
      res["misc"]["recheck_per_stratum"], "proto", res["misc"]["recheck_protocol_sha_ok"],
      res["misc"]["recheck_tail"])
print("manifest spot", res["manifest_spot_ok"], "/", len(spot))
print("pooled", res["pooled"], res["pooled_R"])
