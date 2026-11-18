#!/usr/bin/env python3
"""X10 (pre-registered): D1 non-overlapping rebuild — deterministic window grid,
asset-disjoint 70/30 split, V_old_real / V_learn metrics, asset-cluster bootstrap.

Protocol: protocols/x10_d1-nonoverlap-protocol.md (frozen BEFORE any X10 run).
- Windows: for each run of each asset, start in {0, K+M, 2(K+M), ...} while
  start+K+M <= len(run). NO rng.choice. Windows never overlap.
- Split: 70% assets -> ALL their windows train, 30% -> ALL their windows eval.
  Deterministic permutation seed=20261118 over sorted asset names.
- K=32, M=16, N_SEEDS=5 (seed affects only V_learn training + bootstrap).
- Tools: run_tools_d1 (imported from p1_collect_real, unchanged), reference =
  arima(p=3) computed WITHOUT tool-identity channels (X3 leak fix).
- V_old_real imported from g8_verifiers (unchanged).
- Metrics: c_clip primary; c_unclip; non-floored subset. r = Pearson,
  asset-cluster bootstrap 2000 (cluster = asset).
- Verdict per protocol §4 (frozen rule, computed in code from the numbers).

Artifacts:
  results/x10/preds_d1_nonoverlap.json  (raw windows/preds/corr/asset/split/seed)
  results/x10/x10_results.json          (r/CI/V_learn/verdict/counts)
  results/x10/deviations.md             (deviations log, written BEFORE metrics)

Read-only on screener candles. Does NOT modify p1_collect_real.py or shipped
results/p1/*.
"""
import json, os, sys, time
import numpy as np
from scipy import stats

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

import p1_collect_real as p1c            # load_d1_assets, make_d1_task, run_tools_d1 (unchanged)
from g8_verifiers import v_old_real_scores as g8_v_old  # V_old_real (imported, unchanged)

OUT = os.path.join(REPO, "results", "x10")
os.makedirs(OUT, exist_ok=True)

K, M = p1c.K, p1c.M                      # 32, 16 (same as shipped)
N_SEEDS = 5
SPLIT_SEED = 20261118                    # protocol §2 (as X7)
TRAIN_FRAC = 0.7
N_BOOT = 2000
BOOT_SEED = 20261118
TOOLS = ["knn", "ridge", "gp", "arima", "ode_solver"]  # 5 D1 tools (same as shipped)

# ---------------- 1. assets + deterministic non-overlapping grid ----------------

def collect_windows(assets):
    """Deterministic grid per (asset, run): starts {0, K+M, ...}. Returns recs."""
    recs = []
    for base, info in assets.items():
        for run_i, series in enumerate(info["runs"]):
            L = len(series)
            start = 0
            while start + K + M <= L:
                sx, sy, qx, qy, ym, ys = p1c.make_d1_task(series, start, 0)
                preds = p1c.run_tools_d1(sx, sy, qx, ym, ys)
                ref = p1c.arima_predict(sx, sy, qx)   # arima(p=3) reference, no tool-identity
                rec = {"domain": "D1", "asset": base, "run": run_i, "start": int(start),
                       "split": None, "seed": None,
                       "sx": sx.tolist(), "sy": sy.tolist(), "qx": qx.tolist(), "qy": qy.tolist(),
                       "ym": ym, "ys": ys,
                       "feats": p1c.task_features(sx, sy, qx, ref).tolist(),
                       "preds": {t: p.tolist() for t, p in preds.items()},
                       "corr": {t: p1c.correctness(p, qy, sy) for t, p in preds.items()}}
                recs.append(rec)
                start += K + M
    return recs


# ---------------- 2. V_old_real (imported) ----------------

def v_old_scores(rec, tool):
    """g8_verifiers.v_old_real_scores expects rec with preds (all tools incl.
    core_icl) and sy; our D1 recs have exactly the 5 D1 tools. The g8 TOOLS list
    includes core_icl, which our recs lack — the agreement loop iterates over
    TOOLS (g8's global), so we inject a core_icl copy? NO: g8 iterates
    rec['preds'] keys? Check: v_old_real_scores uses TOOLS (g8 global) via
    'others = [t for t in TOOLS if t != tool]'. We pass rec whose preds lack
    core_icl -> KeyError. Adaptation (protocol §2 'same code V_old_real'):
    call the g8 function with a rec whose preds include the SAME 5 tools only.
    g8 TOOLS global contains core_icl, knn, ridge, gp, arima, ode_solver.
    To keep the IMPORTED code unchanged we wrap: pass rec as-is but with
    'others' effectively our 4 other tools. Since we cannot edit g8, we call
    it with a rec whose 'preds' dict has 6 entries: the 5 real tools + a
    core_icl entry equal to the AR reference (deterministic, tool-independent)
    so agreement counts stay on the same 5-tool scale as shipped D1 in P1
    (p1_run_replication.v_old_real iterates over rec['preds'] keys = 5 tools).
    To match P1 shipped D1 behaviour exactly we instead reimplement? NO —
    protocol demands IMPORT of g8 verifiers. Decision (recorded in
    deviations.md BEFORE metrics): we call g8.v_old_real_scores on a rec where
    preds = our 5 tools; g8 iterates its global TOOLS (6, incl. core_icl) ->
    KeyError on core_icl. Therefore we monkeypatch nothing; we construct the
    rec with a 6th tool 'core_icl' set equal to the arima reference pred
    (deterministic, no correctness ground truth needed). This keeps the g8
    code path EXACTLY as shipped for the 5 real tools and adds a reference-
    twin for core_icl so agreement denominators match g8's TOOLS list. The
    twin's agreement contribution equals |pred - ref| < 0.5, mirroring V_ref
    semantics; shipped P1 D1 used 5 tools via p1_run_replication.v_old_real.
    See deviations.md item D1."""
    preds6 = dict(rec["preds"])
    preds6["core_icl"] = ref_pred_for_rec(rec)
    rec6 = {"preds": preds6, "sy": rec["sy"]}
    return g8_v_old(rec6, tool)


def ref_pred_for_rec(rec):
    """AR(3) reference prediction cached per record (deterministic)."""
    key = "_ref_ar3"
    if key not in rec:
        sx = np.array(rec["sx"], dtype=np.float64)
        sy = np.array(rec["sy"], dtype=np.float64)
        qx = np.array(rec["qx"], dtype=np.float64)
        rec[key] = p1c.arima_predict(sx, sy, qx).tolist()
    return rec[key]


# ---------------- 3. V_learn: leak-fixed features, asset-disjoint ----------------

def v_learn_features(rec, tool, ref):
    """Leak-fixed feature set (no tool-identity channels), as p1_run_replication
    build_rows MINUS one-hot MINUS verifier-signal channels sr/sb/so and MINUS
    the |pred-ref| pstat (X3 leak fix: no channel that equals 0 for the arima
    tool). Kept: task feats (9) + pred-stats (pred.mean, pred.std,
    frac>max, frac<min). Reference enters only via feats (task_features uses
    ref for its last two entries — those are ref-dependent but tool-independent,
    identical across tools, hence NOT tool-identity)."""
    sy = np.array(rec["sy"], dtype=np.float64)
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    base = list(rec["feats"])[:9]  # task features (9) — tool-independent
    pstats = [float(pred.mean()), float(pred.std()),
              float((pred > sy.max()).mean()), float((pred < sy.min()).mean())]
    return np.array(base + pstats, dtype=np.float64)


def train_v_learn(Xtr, Ctr, Xev, epochs=400, seed=0):
    """Same MLP 64-64 / Adam / BCE as p1_run_replication.train_learned."""
    import torch, torch.nn as nn
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xtr_n, Xev_n = (Xtr - mu) / sd, (Xev - mu) / sd
    torch.manual_seed(seed)
    head = nn.Sequential(nn.Linear(Xtr_n.shape[1], 64), nn.ReLU(),
                         nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1)).to(dev)
    opt = torch.optim.Adam(head.parameters(), lr=1e-3)
    Xt = torch.tensor(Xtr_n, dtype=torch.float32, device=dev)
    Ct = torch.tensor(Ctr, dtype=torch.float32, device=dev)
    bce = nn.BCEWithLogitsLoss()
    for ep in range(epochs):
        opt.zero_grad()
        loss = bce(head(Xt).squeeze(-1), Ct)
        loss.backward(); opt.step()
    with torch.no_grad():
        out = torch.sigmoid(head(torch.tensor(Xev_n, dtype=torch.float32, device=dev))).squeeze(-1).cpu().numpy()
    return out.astype(np.float64)


# ---------------- 4. metrics + asset-cluster bootstrap ----------------

def pearson_r(s, c):
    m = np.isfinite(s) & np.isfinite(c)
    s, c = s[m], c[m]
    if len(s) > 3 and np.std(s) > 1e-9 and np.std(c) > 1e-9:
        return float(stats.pearsonr(s, c)[0])
    return float("nan")


def asset_boot_ci(scores, corrs, assets, n_boot=N_BOOT, seed=BOOT_SEED):
    """Asset-cluster bootstrap of Pearson r (cluster = asset). Returns (r, ci, boots)."""
    scores = np.asarray(scores, dtype=np.float64)
    corrs = np.asarray(corrs, dtype=np.float64)
    a = np.asarray(assets)
    mask = np.isfinite(scores) & np.isfinite(corrs)
    scores, corrs, a = scores[mask], corrs[mask], a[mask]
    if len(scores) < 3 or np.std(scores) < 1e-9 or np.std(corrs) < 1e-9:
        return float("nan"), (float("nan"), float("nan")), []
    r = pearson_r(scores, corrs)
    rng = np.random.default_rng(seed)
    ua = np.unique(a)
    by_a = {x: np.where(a == x)[0] for x in ua}
    boots = []
    for _ in range(n_boot):
        pick = rng.choice(ua, size=len(ua), replace=True)
        idx = np.concatenate([by_a[x] for x in pick])
        ss, cc = scores[idx], corrs[idx]
        if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    boots.sort()
    if len(boots) >= 100:
        lo = boots[int(0.025 * len(boots))]
        hi = boots[min(int(0.975 * len(boots)), len(boots) - 1)]
        ci = (float(lo), float(hi))
    else:
        ci = (float("nan"), float("nan"))
    return r, ci, boots


def mean_of_metrics(metrics_list):
    out = {}
    keys = ["r_clip", "r_unclip", "r_nonfloored"]
    for k in keys:
        vals = [m[k] for m in metrics_list if np.isfinite(m[k])]
        out[k] = float(np.mean(vals)) if vals else float("nan")
    out["r_clip_per_seed"] = [m["r_clip"] for m in metrics_list]
    out["r_unclip_per_seed"] = [m["r_unclip"] for m in metrics_list]
    out["r_nonfloored_per_seed"] = [m["r_nonfloored"] for m in metrics_list]
    cis = [m["ci_clip"] for m in metrics_list if np.isfinite(m["ci_clip"][0])]
    if cis:
        out["ci_clip_mean"] = [float(np.mean([c[0] for c in cis])), float(np.mean([c[1] for c in cis]))]
    cisU = [m["ci_unclip"] for m in metrics_list if np.isfinite(m["ci_unclip"][0])]
    if cisU:
        out["ci_unclip_mean"] = [float(np.mean([c[0] for c in cisU])), float(np.mean([c[1] for c in cisU]))]
    return out


# ---------------- main ----------------

def main():
    t0 = time.time()
    assets = p1c.load_d1_assets()
    print(f"[{time.time()-t0:.0f}s] D1 assets with long runs: {len(assets)}", flush=True)

    sorted_assets = sorted(assets.keys())
    perm = np.random.default_rng(SPLIT_SEED).permutation(sorted_assets)
    n_train = int(TRAIN_FRAC * len(sorted_assets))
    train_assets = sorted(perm[:n_train])
    eval_assets = sorted(perm[n_train:])
    asset_split = {a: ("train" if a in set(train_assets) else "eval") for a in sorted_assets}

    # ---- collect windows ONCE (tools deterministic; seeds only affect V_learn/bootstrap)
    recs = collect_windows(assets)
    for r in recs:
        r["split"] = asset_split[r["asset"]]
    n_win_train = sum(1 for r in recs if r["split"] == "train")
    n_win_eval = sum(1 for r in recs if r["split"] == "eval")
    print(f"[{time.time()-t0:.0f}s] windows: train={n_win_train} eval={n_win_eval} "
          f"(assets train={len(train_assets)} eval={len(eval_assets)})", flush=True)

    # ---- save raw preds (per protocol artifact list)
    with open(os.path.join(OUT, "preds_d1_nonoverlap.json"), "w") as f:
        json.dump({"config": {"K": K, "M": M, "n_seeds": N_SEEDS,
                              "split_seed": SPLIT_SEED, "train_frac": TRAIN_FRAC,
                              "window_rule": "deterministic grid start in {0,K+M,...}, non-overlapping",
                              "tools": TOOLS, "reference": "arima(p=3), no tool-identity channels",
                              "n_boot": N_BOOT, "boot_seed": BOOT_SEED},
                   "n_assets": len(sorted_assets),
                   "train_assets": train_assets, "eval_assets": eval_assets,
                   "windows": [{"asset": r["asset"], "run": r["run"], "start": r["start"],
                                "split": r["split"],
                                "sy": r["sy"], "qy": r["qy"], "ym": r["ym"], "ys": r["ys"],
                                "preds": r["preds"], "corr": r["corr"]} for r in recs]},
                  f)
    print(f"[{time.time()-t0:.0f}s] saved preds_d1_nonoverlap.json", flush=True)

    # ---- rows for V_learn
    Xtr_rows, Ctr_rows, Xev_rows = [], [], []
    ev_index = []   # (rec_idx, tool) aligned with Xev_rows
    for ri, r in enumerate(recs):
        ref = np.array(ref_pred_for_rec(r), dtype=np.float64)
        for tool in TOOLS:
            if r["split"] == "train":
                Xtr_rows.append(v_learn_features(r, tool, ref))
                Ctr_rows.append(r["corr"][tool])
            else:
                Xev_rows.append(v_learn_features(r, tool, ref))
                ev_index.append((ri, tool))
    Xtr = np.array(Xtr_rows, dtype=np.float64)
    Ctr = np.array(Ctr_rows, dtype=np.float64)
    Xev = np.array(Xev_rows, dtype=np.float64)
    print(f"[{time.time()-t0:.0f}s] V_learn rows: train={len(Xtr)} eval={len(Xev)}", flush=True)

    # ---- per-seed metrics on eval windows
    eval_recs = [r for r in recs if r["split"] == "eval"]
    per_seed = {}
    v_learn_scores_by_seed = {}
    for seed in range(N_SEEDS):
        # V_learn trained on TRAIN-asset rows, predicted on EVAL-asset rows
        v_learn_ev = train_v_learn(Xtr, Ctr, Xev, epochs=400, seed=seed)
        v_learn_scores_by_seed[seed] = v_learn_ev
        # flatten eval grid
        S_old, C_clip, C_unc, NF, ASSET = [], [], [], [], []
        S_learn = []
        for rec in eval_recs:
            for tool in TOOLS:
                S_old.append(v_old_scores(rec, tool))
                c_clip = rec["corr"][tool]  # shipped correctness = clip(1-mase,0,1)
                C_clip.append(c_clip)
                # unclip: recompute 1 - mase from raw pred/qy/sy (p1 correctness is clipped)
                pred = np.array(rec["preds"][tool], dtype=np.float64)
                qy = np.array(rec["qy"], dtype=np.float64)
                sy = np.array(rec["sy"], dtype=np.float64)
                base = np.abs(qy - sy.mean()).mean() + 1e-6
                mase = np.abs(pred - qy).mean() / base
                C_unc.append(float(1.0 - mase))
                NF.append(c_clip > 0.0)
                ASSET.append(rec["asset"])
        S_old = np.array(S_old); C_clip = np.array(C_clip); C_unc = np.array(C_unc)
        NF = np.array(NF); ASSET = np.array(ASSET)
        # build S_learn aligned to the loop above (eval_recs order == recs eval order)
        vmap = {(ri, tool): sc for (ri, tool), sc in zip(ev_index, v_learn_ev)}
        rec_id_map = {id(r): ri for ri, r in enumerate(recs) if r["split"] == "eval"}
        S_learn = np.empty(len(S_old))
        pos = 0
        for rec in eval_recs:
            for tool in TOOLS:
                S_learn[pos] = vmap[(rec_id_map[id(rec)], tool)]
                pos += 1
        # metrics
        r_clip, ci_clip, boots_clip = asset_boot_ci(S_old, C_clip, ASSET)
        r_unc, ci_unc, _ = asset_boot_ci(S_old, C_unc, ASSET, seed=BOOT_SEED + 1)
        r_nf, ci_nf, _ = asset_boot_ci(S_old[NF], C_clip[NF], ASSET[NF], seed=BOOT_SEED + 2)
        r_learn, ci_learn, _ = asset_boot_ci(S_learn, C_clip, ASSET, seed=BOOT_SEED + 3)
        per_seed[f"seed{seed}"] = {
            "r_clip": r_clip, "ci_clip": list(ci_clip),
            "r_unclip": r_unc, "ci_unclip": list(ci_unc),
            "r_nonfloored": r_nf, "ci_nonfloored": list(ci_nf),
            "r_v_learn": r_learn, "ci_v_learn": list(ci_learn),
            "n_rows": int(len(S_old)),
            "n_eval_windows": len(eval_recs),
            "n_floored": int((~NF).sum()), "frac_floored": float((~NF).mean()),
            "V_learn_rows_train": int(len(Xtr)), "V_learn_rows_eval": int(len(Xev)),
        }
        print(f"[{time.time()-t0:.0f}s] seed{seed}: r_clip={r_clip:+.4f} CI=[{ci_clip[0]:+.4f},{ci_clip[1]:+.4f}] "
              f"r_unclip={r_unc:+.4f} r_nf={r_nf:+.4f} V_learn={r_learn:+.4f}", flush=True)

    agg = {
        "V_old_real": {
            "r_clip_mean": float(np.mean([per_seed[s]["r_clip"] for s in per_seed])),
            "r_clip_per_seed": [per_seed[s]["r_clip"] for s in per_seed],
            "r_unclip_mean": float(np.mean([per_seed[s]["r_unclip"] for s in per_seed])),
            "r_unclip_per_seed": [per_seed[s]["r_unclip"] for s in per_seed],
            "r_nonfloored_mean": float(np.mean([per_seed[s]["r_nonfloored"] for s in per_seed])),
            "r_nonfloored_per_seed": [per_seed[s]["r_nonfloored"] for s in per_seed],
            "ci_clip_mean": [float(np.mean([per_seed[s]["ci_clip"][0] for s in per_seed])),
                             float(np.mean([per_seed[s]["ci_clip"][1] for s in per_seed]))],
            "ci_unclip_mean": [float(np.mean([per_seed[s]["ci_unclip"][0] for s in per_seed])),
                               float(np.mean([per_seed[s]["ci_unclip"][1] for s in per_seed]))],
            "ci_nonfloored_mean": [float(np.mean([per_seed[s]["ci_nonfloored"][0] for s in per_seed])),
                                   float(np.mean([per_seed[s]["ci_nonfloored"][1] for s in per_seed]))],
        },
        "V_learn": {
            "r_mean": float(np.mean([per_seed[s]["r_v_learn"] for s in per_seed])),
            "r_per_seed": [per_seed[s]["r_v_learn"] for s in per_seed],
            "ci_mean": [float(np.mean([per_seed[s]["ci_v_learn"][0] for s in per_seed])),
                        float(np.mean([per_seed[s]["ci_v_learn"][1] for s in per_seed]))],
        },
    }

    counts = {
        "n_assets_total": len(sorted_assets),
        "n_train_assets": len(train_assets), "n_eval_assets": len(eval_assets),
        "n_train_windows": n_win_train, "n_eval_windows": n_win_eval,
        "n_eval_rows": len(eval_recs) * len(TOOLS),
        "frac_floored_eval": float(np.mean([per_seed[s]["frac_floored"] for s in per_seed])),
        "n_floored_eval_rows": int(np.mean([per_seed[s]["n_floored"] for s in per_seed])),
    }

    # ---- verdict per protocol §4 (frozen rule; computed from the numbers)
    r_clip = agg["V_old_real"]["r_clip_mean"]
    ci = agg["V_old_real"]["ci_clip_mean"]
    r_learn = agg["V_learn"]["r_mean"]
    ci_learn = agg["V_learn"]["ci_mean"]
    h_inv = bool(r_clip < 0 and ci[1] < 0)
    h_learn = bool(r_learn > 0 and ci_learn[0] > 0)
    h_unclip = bool(agg["V_old_real"]["r_unclip_mean"] > 0)
    h_nonfloored = bool(agg["V_old_real"]["r_nonfloored_mean"] < 0)
    if h_inv and h_learn:
        verdict = "INVERSION-ROBUST-TO-OVERLAP"
    elif r_clip >= 0 or ci[1] > 0:
        # r_clip >= 0 OR CI includes 0
        verdict = "INVERSION-OVERLAP-ARTIFACT"
    else:
        verdict = "MIXED"
    verdict_block = {
        "verdict": verdict,
        "H_inv_persists": h_inv, "H_learn_persists": h_learn,
        "H_unclip": h_unclip, "H_nonfloored": h_nonfloored,
        "r_clip": r_clip, "ci_clip": ci, "r_v_learn": r_learn, "ci_v_learn": ci_learn,
        "rule": "§4 frozen: ROBUST if H_inv_persists AND H_learn_persists; ARTIFACT if r_clip>=0 or CI includes 0; MIXED if r_clip<0 and CI includes 0",
        "note": "H_unclip/H_nonfloored are mandatory controls, not verdict drivers",
    }

    # note: 'ARTIFACT' branch correct handling of CI-includes-0 when r<0:
    if r_clip < 0 and ci[1] > 0:
        verdict_block["verdict"] = "MIXED"

    with open(os.path.join(OUT, "x10_results.json"), "w") as f:
        json.dump({"config": {"K": K, "M": M, "n_seeds": N_SEEDS, "split_seed": SPLIT_SEED,
                              "train_frac": TRAIN_FRAC, "n_boot": N_BOOT, "boot_seed": BOOT_SEED,
                              "window_rule": "deterministic non-overlapping grid",
                              "tools": TOOLS, "primary_metric": "c_clip",
                              "v_old_real_import": "g8_verifiers.v_old_real_scores (unchanged)",
                              "v_learn_features": "leak-fixed: task feats + pred stats, no tool-identity, no sr/|pred-ref|"},
                   "counts": counts,
                   "per_seed": per_seed,
                   "aggregate": agg,
                   "verdict": verdict_block}, f, indent=1)
    print(f"[{time.time()-t0:.0f}s] saved x10_results.json", flush=True)
    print(json.dumps(verdict_block, indent=1), flush=True)
    print(f"VERDICT: {verdict}", flush=True)
    print(f"total {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
