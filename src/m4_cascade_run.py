"""M4-cascade: paid escalation vs strongest verifier-free control.
Protocol: protocols/m4-cascade-protocol.md @52326ca + D-M4-1 (frozen before computation).
Replay from results/gates/g8_preds.json. V-slots from g8_verifiers (no qy).
Primary contrast: v_cascade - vf_cascade (Astra). Head predicts per-tool correctness;
output choice after buy = argmax predicted corr among {core, bought} (NO eval corr).
"""
import json, os, sys, time, resource
import numpy as np
import torch
import torch.nn as nn

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
from g8_verifiers import reference_pred, v_ref_score, v_boot_score, TOOLS, FAMS
from b2_tools import COSTS

OUT = os.path.join(REPO, "results", "expansion")
os.makedirs(OUT, exist_ok=True)
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
COST = np.array([COSTS[t] for t in TOOLS], dtype=np.float64)
CORE = 0
SCORING_OVERHEAD = 0.12
LAM = 0.05
# D-M4-2 (before metrics): B_PRIMARY is TOTAL cost cap. probe(1)+knn/ridge(2)+scoring(0.12)=3.12.
# Original 2.12 made no buy feasible (degenerate). Frozen fix: 3.12 covers cheapest escalation.
B_PRIMARY = 3.12
DELTA_THR = 0.02
N_BOOT = 2000
BOOT_SEED = 20261120
SPLIT_SEED = 20261120
N_DEV = 150
T0 = time.time()
HARD_STOP_S = 7200

def log(m): print(f"[{time.time()-T0:.0f}s] {m}", flush=True)

def probe_stats(rec):
    pred = np.array(rec["preds"]["core_icl"])
    sy = np.array(rec["sy"]); sx = np.array(rec["sx"])
    ref = reference_pred(rec)
    scale = sy.std() + 1e-6
    return [float(pred.mean()), float(pred.std()),
            float(np.abs(pred - ref).mean() / scale),
            float((pred > sy.max()).mean()), float((pred < sy.min()).mean()),
            float(sy.mean()), float(scale), float(len(sy)), float(sx.shape[1]),
            float(np.abs(np.diff(pred)).mean() / scale)]

def v_slots(rec, ref, ti):
    out = []
    for tool in TOOLS:
        out.extend([v_ref_score(rec, tool, ref), v_boot_score(rec, tool, seed=ti)])
    return out

def build_rows(recs, with_v):
    """One row per (task, tool): features -> predict correctness[tool]."""
    rows, corr_t, task_id, tool_id = [], [], [], []
    for ti, rec in enumerate(recs):
        base = list(rec["feats"]) + probe_stats(rec)
        ref = reference_pred(rec)
        vs = v_slots(rec, ref, ti) if with_v else []
        for tj, tool in enumerate(TOOLS):
            oh = [0.0] * len(TOOLS); oh[tj] = 1.0
            rows.append(base + vs + oh)
            corr_t.append(rec["corr"][tool]); task_id.append(ti); tool_id.append(tj)
    return (np.array(rows, dtype=np.float32), np.array(corr_t, dtype=np.float32),
            np.array(task_id), np.array(tool_id))

def train_head(X, y, seed, epochs=400):
    mu, sd = X.mean(0), X.std(0) + 1e-6
    torch.manual_seed(seed)
    head = nn.Sequential(nn.Linear(X.shape[1], 64), nn.ReLU(),
                         nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1)).to(DEV)
    opt = torch.optim.Adam(head.parameters(), lr=1e-3)
    Xt = torch.tensor((X - mu) / sd, device=DEV); yt = torch.tensor(y, device=DEV)
    mse = nn.MSELoss()
    for ep in range(epochs):
        opt.zero_grad(); loss = mse(head(Xt).squeeze(-1), yt); loss.backward(); opt.step()
    return head, mu, sd

def predict_corr(head, mu, sd, recs, with_v):
    X, _, tid, tjid = build_rows(recs, with_v)
    with torch.no_grad():
        p = head(torch.tensor((X - mu) / sd, device=DEV)).squeeze(-1).cpu().numpy()
    return p.reshape(len(recs), len(TOOLS))

def select(recs, pred_corr, budget):
    """Per task: stop (core, cost 1) or buy t (cost 1+COSTS[t]+overhead),
    then output = argmax PREDICTED corr among {core, t}. No eval corr used."""
    n = len(recs)
    buy_cost = COST[CORE] + COST + SCORING_OVERHEAD  # per tool
    feasible_buy = (buy_cost <= budget + 1e-9)
    feasible_buy[CORE] = False
    # net gain stop
    ng_stop = pred_corr[:, CORE] - LAM * COST[CORE]
    # net gain buy t: output best predicted of {core, t}
    best_out_corr = np.maximum(pred_corr[:, CORE][:, None], pred_corr)  # (n,T)
    ng_buy = best_out_corr - LAM * buy_cost[None, :]
    ng_buy = np.where(feasible_buy[None, :], ng_buy, -np.inf)
    best_buy_t = ng_buy.argmax(1)
    best_buy_ng = ng_buy[np.arange(n), best_buy_t]
    do_buy = best_buy_ng > ng_stop
    corr_out, cost_out, switched, esc = [], [], [], []
    for i in range(n):
        if do_buy[i]:
            t = best_buy_t[i]
            use = CORE if pred_corr[i, CORE] >= pred_corr[i, t] else t
            # realized corr from replay (eval outcome, used ONLY for measurement)
            c = recs[i]["corr"][TOOLS[use]]
            k = buy_cost[t]
            corr_out.append(c); cost_out.append(k); switched.append(use != CORE); esc.append(True)
        else:
            corr_out.append(recs[i]["corr"]["core_icl"]); cost_out.append(COST[CORE])
            switched.append(False); esc.append(False)
    return np.array(corr_out), np.array(cost_out), np.array(switched), np.array(esc)

def boot_delta(a, b, seed=BOOT_SEED):
    rng = np.random.default_rng(seed); n = len(a); ds = []
    for _ in range(N_BOOT):
        idx = rng.choice(n, size=n, replace=True)
        ds.append(float(a[idx].mean() - b[idx].mean()))
    ds.sort()
    return float(a.mean() - b.mean()), ds[int(0.025*N_BOOT)], ds[int(0.975*N_BOOT)-1]

def main():
    d = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
    results = {}
    for skey, s in d["seeds"].items():
        if time.time() - T0 > HARD_STOP_S: log("HARD STOP"); break
        seed = int(skey[-1])
        tr, ev = s["train"], s["eval"]
        rng = np.random.default_rng(SPLIT_SEED + seed)
        perm = rng.permutation(len(ev))
        dev_idx, test_idx = sorted(perm[:N_DEV]), sorted(perm[N_DEV:])
        ev_dev = [ev[i] for i in dev_idx]; ev_test = [ev[i] for i in test_idx]
        Xtr_v, ytr_v, _, _ = build_rows(tr, True)
        Xtr_f, ytr_f, _, _ = build_rows(tr, False)
        head_v, mu_v, sd_v = train_head(Xtr_v, ytr_v, seed)
        head_f, mu_f, sd_f = train_head(Xtr_f, ytr_f, seed + 7)
        pc_dev_v = predict_corr(head_v, mu_v, sd_v, ev_dev, True)
        pc_dev_f = predict_corr(head_f, mu_f, sd_f, ev_dev, False)
        cd_v, kd_v, _, _ = select(ev_dev, pc_dev_v, B_PRIMARY)
        cd_f, kd_f, _, _ = select(ev_dev, pc_dev_f, B_PRIMARY)
        dev_gain = float(cd_v.mean() - cd_f.mean())
        # TEST held-out (opened once)
        pc_v = predict_corr(head_v, mu_v, sd_v, ev_test, True)
        pc_f = predict_corr(head_f, mu_f, sd_f, ev_test, False)
        ct_v, kt_v, swt_v, esc_v = select(ev_test, pc_v, B_PRIMARY)
        ct_f, kt_f, swt_f, esc_f = select(ev_test, pc_f, B_PRIMARY)
        cp = np.array([r["corr"]["core_icl"] for r in ev_test])
        kp = np.full(len(ev_test), COST[CORE])
        # oracle_feasible: full-info best output among feasible buys + stop
        co, ko = [], []
        buy_cost = COST[CORE] + COST + SCORING_OVERHEAD
        for rec in ev_test:
            corr = np.array([rec["corr"][t] for t in TOOLS])
            best_ng = corr[CORE] - LAM * COST[CORE]; best_use = CORE; best_k = COST[CORE]
            for t in range(len(TOOLS)):
                if t == CORE or buy_cost[t] > B_PRIMARY + 1e-9: continue
                use = CORE if corr[CORE] >= corr[t] else t
                ng = corr[use] - LAM * buy_cost[t]
                if ng > best_ng: best_ng = ng; best_use = use; best_k = buy_cost[t]
            co.append(corr[best_use]); ko.append(best_k)
        co = np.array(co); ko = np.array(ko)
        d_vf, lo_vf, hi_vf = boot_delta(ct_v, ct_f)
        d_vp, lo_vp, hi_vp = boot_delta(ct_v, cp)
        d_fp, lo_fp, hi_fp = boot_delta(ct_f, cp)
        d_or, lo_or, hi_or = boot_delta(co, ct_f)
        fams_test = np.array([r["fam"] for r in ev_test])
        per_fam = {}
        for fam in FAMS:
            m = fams_test == fam
            if m.sum() < 3: continue
            df, lf, hf = boot_delta(ct_v[m], ct_f[m])
            per_fam[fam] = {"delta_v_vs_vf": df, "ci": [lf, hf], "n": int(m.sum()),
                            "corr_v": float(ct_v[m].mean()), "corr_vf": float(ct_f[m].mean())}
        results[skey] = {
            "n_test": len(ev_test), "dev_gain_v_vs_vf": dev_gain,
            "arms": {"v_cascade": {"corr": float(ct_v.mean()), "cost": float(kt_v.mean()), "esc_rate": float(esc_v.mean()), "switched": float(swt_v.mean())},
                     "vf_cascade": {"corr": float(ct_f.mean()), "cost": float(kt_f.mean()), "esc_rate": float(esc_f.mean()), "switched": float(swt_f.mean())},
                     "probe_only": {"corr": float(cp.mean()), "cost": float(kp.mean())},
                     "oracle_feasible": {"corr": float(co.mean()), "cost": float(ko.mean())}},
            "delta_v_vs_vf": {"mean": d_vf, "ci_lo": lo_vf, "ci_hi": hi_vf},
            "delta_v_vs_probe": {"mean": d_vp, "ci_lo": lo_vp, "ci_hi": hi_vp},
            "delta_vf_vs_probe": {"mean": d_fp, "ci_lo": lo_fp, "ci_hi": hi_fp},
            "delta_oracle_vs_vf": {"mean": d_or, "ci_lo": lo_or, "ci_hi": hi_or},
            "per_family": per_fam,
            "_test_corr_v": ct_v.tolist(), "_test_corr_vf": ct_f.tolist(), "_test_corr_probe": cp.tolist(),
        }
        log(f"{skey}: dev_gain={dev_gain:+.4f} test d(v-vf)={d_vf:+.4f}[{lo_vf:+.4f},{hi_vf:+.4f}] d(v-probe)={d_vp:+.4f} cost_v={kt_v.mean():.2f} esc_v={esc_v.mean():.2f}")
        json.dump(results, open(os.path.join(OUT, "m4_results.json"), "w"), indent=1)
    all_v = np.concatenate([np.array(results[s]["_test_corr_v"]) for s in results])
    all_f = np.concatenate([np.array(results[s]["_test_corr_vf"]) for s in results])
    all_p = np.concatenate([np.array(results[s]["_test_corr_probe"]) for s in results])
    d_vf, lo_vf, hi_vf = boot_delta(all_v, all_f)
    d_vp, lo_vp, hi_vp = boot_delta(all_v, all_p)
    mean_cost_v = float(np.mean([results[s]["arms"]["v_cascade"]["cost"] for s in results]))
    if lo_vf > 0 and d_vf >= DELTA_THR and mean_cost_v <= B_PRIMARY and d_vp >= DELTA_THR:
        verdict = "M4-POSITIVE"
    elif hi_vf < 0:
        verdict = "M4-NEGATIVE"
    elif d_vf < DELTA_THR and d_vp >= DELTA_THR:
        verdict = "M4-REDUNDANT"
    else:
        verdict = "M4-INCONCLUSIVE"
    summary = {"protocol": "m4-cascade-protocol.md@52326ca+D-M4-1",
               "pooled_delta_v_vs_vf": d_vf, "ci_lo": lo_vf, "ci_hi": hi_vf,
               "pooled_delta_v_vs_probe": d_vp, "ci_probe": [lo_vp, hi_vp],
               "mean_cost_v": mean_cost_v, "budget": B_PRIMARY, "threshold": DELTA_THR,
               "verdict": verdict, "n_seeds": len(results),
               "wall_s": round(time.time()-T0, 1),
               "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1024*1024), 1)}
    json.dump(summary, open(os.path.join(OUT, "m4_summary.json"), "w"), indent=1)
    log("SUMMARY " + json.dumps(summary))

if __name__ == "__main__":
    main()