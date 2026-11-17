"""G8 step 2: compute NEW verifier classes on REAL predictions (no ground-truth in signals).
Arms (G8-protocol.md): V_ref (reference-model residual), V_boot (bootstrap uncertainty),
V_learn (learned verifier on non-cyclic features), V_old_real (honest old-class baseline).
Metrics: Pearson/Spearman r(score, correctness) per-family + pooled on EVAL.
Pre-registered GO: >=1 class pooled r>+0.2 (p<0.05) AND positive r on >=4/6 families.
"""
from __future__ import annotations
import argparse, json, time
import numpy as np
import torch
import torch.nn as nn
from scipy import stats
from b2_tools import knn_predict, ridge_predict, arima_predict, COSTS

FAMS = ["SCM", "GP", "NL", "SW", "ODE", "AR"]
TOOLS = ["core_icl", "knn", "ridge", "gp", "arima", "ode_solver"]
TIME_FAMS = {"AR", "ODE", "SW"}  # time-indexed dynamics -> AR(p) reference


def arr(rec, key):
    return np.array(rec[key], dtype=np.float64)


def reference_pred(rec):
    """Cheap reference model fitted on support ONLY (no qy). AR(p) for time families,
    ridge otherwise. Returns prediction on query in standardized-y space."""
    sx, sy, qx = arr(rec, "sx"), arr(rec, "sy"), arr(rec, "qx")
    fam = rec["fam"]
    if fam in TIME_FAMS and sx.shape[1] >= 1:
        try:
            return arima_predict(sx, sy, qx, p=3)
        except Exception:
            pass
    sx5 = np.zeros((len(sx), 5)); sx5[:, :sx.shape[1]] = sx
    qx5 = np.zeros((len(qx), 5)); qx5[:, :qx.shape[1]] = qx
    return ridge_predict(sx5, sy, qx5)


def v_ref_score(rec, tool, ref):
    pred = np.array(rec["preds"][tool])
    scale = np.std(arr(rec, "sy")) + 1e-6
    return float(-np.abs(pred - ref).mean() / scale)


def v_boot_score(rec, tool, B=8, seed=0):
    """Bootstrap epistemic uncertainty of a CHEAP tool (knn/ridge) on query.
    High variance -> unreliable regime. Score = -std/scale (higher=better)."""
    sx, sy, qx = arr(rec, "sx"), arr(rec, "sy"), arr(rec, "qx")
    sx5 = np.zeros((len(sx), 5)); sx5[:, :sx.shape[1]] = sx
    qx5 = np.zeros((len(qx), 5)); qx5[:, :qx.shape[1]] = qx
    rng = np.random.default_rng(seed)
    n = len(sy)
    preds = []
    for b in range(B):
        idx = rng.choice(n, size=n, replace=True)
        try:
            if tool in ("knn", "core_icl"):
                preds.append(knn_predict(sx5[idx], sy[idx], qx5))
            else:
                preds.append(ridge_predict(sx5[idx], sy[idx], qx5))
        except Exception:
            continue
    if len(preds) < 2:
        return 0.0
    scale = np.std(sy) + 1e-6
    return float(-np.std(np.stack(preds), axis=0).mean() / scale)


def v_old_real_scores(rec, tool):
    """Honest old-class V1 (range/bounded) + V2 (cross-tool agreement) on REAL preds."""
    pred = np.array(rec["preds"][tool])
    sy = arr(rec, "sy")
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in TOOLS if t != tool]
    agree = 0
    for o in others:
        d = np.abs(pred - np.array(rec["preds"][o])).mean()
        agree += int(d < 0.5)
    v2 = agree / len(others)
    return 0.5 * v1 + 0.5 * v2


def build_verifier_dataset(recs):
    """One row per (task, tool). Features NEVER include correctness."""
    rows, scores_ref, scores_boot, scores_old, correct, fams, tools_idx = [], [], [], [], [], [], []
    refs = {}
    for ti, rec in enumerate(recs):
        ref = reference_pred(rec)
        refs[ti] = ref
        sy = arr(rec, "sy"); pred_all = {t: np.array(rec["preds"][t]) for t in TOOLS}
        for tj, tool in enumerate(TOOLS):
            pred = pred_all[tool]
            sr = v_ref_score(rec, tool, ref)
            sb = v_boot_score(rec, tool, seed=ti)
            so = v_old_real_scores(rec, tool)
            # non-cyclic features: task feats + tool one-hot + signals + pred-vs-support stats
            base = list(rec["feats"])
            oh = [0.0] * len(TOOLS); oh[tj] = 1.0
            pstats = [float(pred.mean()), float(pred.std()),
                      float(np.abs(pred - ref).mean()),
                      float((pred > sy.max()).mean()), float((pred < sy.min()).mean())]
            rows.append(base + oh + [sr, sb, so] + pstats)
            scores_ref.append(sr); scores_boot.append(sb); scores_old.append(so)
            correct.append(rec["corr"][tool]); fams.append(rec["fam"]); tools_idx.append(tj)
    return (np.array(rows, dtype=np.float32), np.array(scores_ref), np.array(scores_boot),
            np.array(scores_old), np.array(correct), np.array(fams), np.array(tools_idx))


def corr_report(score, correct, fams, label):
    out = {"label": label}
    mask = np.isfinite(score) & np.isfinite(correct)
    s, c = score[mask], correct[mask]
    if len(s) > 3 and np.std(s) > 1e-9:
        r, p = stats.pearsonr(s, c)
        rho, _ = stats.spearmanr(s, c)
    else:
        r, p, rho = 0.0, 1.0, 0.0
    out["pooled_r"] = float(r); out["pooled_p"] = float(p); out["pooled_rho"] = float(rho)
    per = {}
    pos_fams = 0
    for fam in FAMS:
        fm = fams[mask] == fam
        if fm.sum() > 3 and np.std(s[fm]) > 1e-9:
            rf, pf = stats.pearsonr(s[fm], c[fm])
        else:
            rf, pf = 0.0, 1.0
        per[fam] = {"r": float(rf), "p": float(pf), "n": int(fm.sum())}
        if rf > 0:
            pos_fams += 1
    out["per_family"] = per; out["positive_families"] = pos_fams
    out["GO_pooled"] = bool(r > 0.2 and p < 0.05)
    out["GO_families"] = bool(pos_fams >= 4)
    out["GO"] = bool(out["GO_pooled"] and out["GO_families"])
    return out


def train_learned_verifier(Xtr, Ctr, Xev, epochs=400, seed=0):
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xtr_n, Xev_n = (Xtr - mu) / sd, (Xev - mu) / sd
    torch.manual_seed(seed)
    head = nn.Sequential(nn.Linear(Xtr_n.shape[1], 64), nn.ReLU(),
                         nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1)).to(dev)
    opt = torch.optim.Adam(head.parameters(), lr=1e-3)
    Xt = torch.tensor(Xtr_n, device=dev); Ct = torch.tensor(Ctr, dtype=torch.float32, device=dev)
    bce = nn.BCEWithLogitsLoss()
    for ep in range(epochs):
        opt.zero_grad()
        loss = bce(head(Xt).squeeze(-1), Ct)
        loss.backward(); opt.step()
    with torch.no_grad():
        return torch.sigmoid(head(torch.tensor(Xev_n, device=dev))).squeeze(-1).cpu().numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preds", default="results/g8_preds.json")
    ap.add_argument("--out", default="results/g8_verifiers.json")
    args = ap.parse_args()
    data = json.load(open(args.preds))
    t0 = time.time()
    results = {}
    for skey, sdata in data["seeds"].items():
        Xtr, sr_tr, sb_tr, so_tr, Ctr, ftr, ttr = build_verifier_dataset(sdata["train"])
        Xev, sr_ev, sb_ev, so_ev, Cev, fev, tev = build_verifier_dataset(sdata["eval"])
        learned = train_learned_verifier(Xtr, Ctr, Xev, seed=int(skey[-1]))
        reports = {
            "V_ref": corr_report(sr_ev, Cev, fev, "reference-model residual"),
            "V_boot": corr_report(sb_ev, Cev, fev, "bootstrap uncertainty"),
            "V_learn": corr_report(learned, Cev, fev, "learned verifier"),
            "V_old_real": corr_report(so_ev, Cev, fev, "honest old-class V1+V2"),
        }
        results[skey] = reports
        line = " ".join(f"{k}:r={v['pooled_r']:+.3f}(fam{v['positive_families']}/6{' GO' if v['GO'] else ''})" for k, v in reports.items())
        print(f"[{time.time()-t0:.0f}s] {skey} {line}", flush=True)
        with open(args.out, "w") as f:
            json.dump({"config": vars(args), "results": results}, f, indent=2)
    # aggregate across seeds
    agg = {}
    for arm in ["V_ref", "V_boot", "V_learn", "V_old_real"]:
        rs = [results[s][arm]["pooled_r"] for s in results]
        go_seeds = sum(results[s][arm]["GO"] for s in results)
        fam_pos = [results[s][arm]["positive_families"] for s in results]
        agg[arm] = {"mean_r": float(np.mean(rs)), "std_r": float(np.std(rs)),
                    "GO_seeds": int(go_seeds), "mean_positive_families": float(np.mean(fam_pos))}
    print("\n=== AGGREGATE ===", flush=True)
    for arm, a in agg.items():
        print(f"{arm:12s} mean_r={a['mean_r']:+.3f}±{a['std_r']:.3f} GO_seeds={a['GO_seeds']}/3 fam+={a['mean_positive_families']:.1f}/6", flush=True)
    with open(args.out, "w") as f:
        json.dump({"config": vars(args), "results": results, "aggregate": agg}, f, indent=2)
    print(f"Saved {args.out}; total {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()