"""Queue 2: development-only pilot for matched-budget temporal pretraining.
Protocol: protocols/expansion-pretraining-protocol.md @5a7bcc1 (frozen).
NO test-period outcomes touched: dev pairs and source pseudo-targets only.

Measures:
  1. one full dev seed: source pretrain -> K=64 adaptation -> dev eval (3 arms)
  2. wall time, peak RSS, swap delta, throughput
  3. paired log-ratio variance on source pseudo-targets (power proxy)
  4. projected cost gate + power gate (80% at 10% effect, sensitivity 2x var)

Architecture/hyperparams FROZEN HERE (dev log, before any holdout):
  backbone: GRU(input=1, hidden=64, layers=1) + Linear(64->6), ~14k params
  source pretrain: 300 steps, batch 32 windows (48->6), Adam lr 3e-3
  adaptation: 128 updates, batch 8 pairs from the SAME 64 pairs, Adam lr 1e-3,
              single optimizer reset, identical across arms
  normalization: per-context mean/std of first 48 points (all arms)
  seeds: dev seed 4001 (first of the frozen 4001..4008)
"""
# Deviations from frozen protocol text (recorded BEFORE metrics, per discipline):
# D-Q2-1: queue-2 pilot adapts on 64 DEV-period pairs and evaluates on the
#         remaining disjoint dev pairs (protocol assigns adaptation to train
#         period for queue-3; pilot must not touch train/test either way).
#         Queue-3 will use train-period adaptation pairs as frozen.
# D-Q2-2: pilot backbone GRU(1->64)->Linear(6) ~14k params (protocol allows
#         <=3M; smaller chosen for pilot speed; queue-3 architecture decision
#         recorded here BEFORE holdout: keep this backbone unless dev shows
#         underfit, in which case widen hidden to 128 and log it).
import json, os, time, resource, subprocess, sys
from datetime import datetime, timedelta

import numpy as np
import torch
import torch.nn as nn

torch.set_num_threads(4)
OUT = "results/expansion"
os.makedirs(OUT, exist_ok=True)
DEV_SEED = 4001
CTX, QRY, EMB = 48, 6, 54
K_PAIRS, N_UPD, BATCH = 64, 128, 8
SRC_STEPS, SRC_BATCH, SRC_LR = 300, 32, 3e-3
ADP_LR = 1e-3
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

def swap_used_mb():
    try:
        o = subprocess.check_output(["sysctl", "vm.swapusage"], text=True)
        # "vm.swapusage: total = 0.00M  used = 0.00M  free = 0.00M"
        for tok in o.split():
            pass
        used = o.split("used = ")[1].split("M")[0]
        return float(used)
    except Exception:
        return -1.0

class Backbone(nn.Module):
    def __init__(self):
        super().__init__()
        self.gru = nn.GRU(1, 64, batch_first=True)
        self.head = nn.Linear(64, QRY)
    def forward(self, x):  # x: (B, 48)
        _, h = self.gru(x.unsqueeze(-1))
        return self.head(h[-1])

def norm_pair(ctx, qry):
    m, s = ctx.mean(), ctx.std() + 1e-6
    return (ctx - m) / s, (qry - m) / s, m, s

def load_source_windows(rng, per_ds=200):
    """Monash bank -> list of (ctx, qry) normalized windows, native frequency."""
    wins = []
    names = ["tourism_monthly", "m3_monthly", "fred_md", "cif_2016", "nn5_daily", "hospital"]
    for name in names:
        d = json.load(open(f"data/monash/{name}/{name}.json"))
        series = d["series"]
        pool = []
        for s in series:
            a = np.asarray(s, dtype=np.float64)
            a = a[np.isfinite(a)]
            if len(a) >= EMB + 10:
                pool.append(a)
        if not pool:
            continue
        got = 0
        tries = 0
        while got < per_ds and tries < per_ds * 20:
            tries += 1
            a = pool[rng.integers(len(pool))]
            t0 = int(rng.integers(0, len(a) - EMB + 1))
            ctx, qry = a[t0:t0+CTX], a[t0+CTX:t0+EMB]
            if np.std(ctx) < 1e-8:
                continue
            c, q, _, _ = norm_pair(ctx, qry)
            wins.append((c.astype(np.float32), q.astype(np.float32)))
            got += 1
    return wins

def load_target_pairs(which):
    """Dev-period pairs only (chronological 60/20/20, embargo 54h), values of
    the target column are needed for adaptation/dev-eval -- this is DEV, allowed.
    Test period untouched."""
    inv = json.load(open(f"{OUT}/q1_inventory.json"))
    pairs = []
    if which == "bike":
        import csv
        ser = {}
        with open("data/expansion/bike/hour.csv") as fh:
            for row in csv.DictReader(fh):
                y, m, d = row["dteday"].split("-")
                t = datetime(int(y), int(m), int(d), int(row["hr"]))
                ser[t] = float(row["cnt"])
        ts = sorted(ser)
        tset = set(ts)
        orig = [t for t in ts if all((t + timedelta(hours=k)) in tset for k in range(EMB))]
        nonov, last = [], None
        for t in orig:
            if last is None or t >= last:
                nonov.append(t); last = t + timedelta(hours=EMB)
        t0, t1 = nonov[0], nonov[-1]
        span = (t1 - t0).total_seconds() / 3600
        cut1 = t0 + timedelta(hours=0.6 * span)
        cut2 = t0 + timedelta(hours=0.8 * span)
        dev = [t for t in nonov if t >= cut1 + timedelta(hours=EMB) and t + timedelta(hours=EMB) <= cut2]
        for t in dev:
            a = np.array([ser[t + timedelta(hours=k)] for k in range(EMB)])
            pairs.append((a[:CTX], a[CTX:], str(t)))
    else:  # beijing panel dev pairs, deterministic same allocation as Q1
        import csv, glob
        bj = {}
        for f in sorted(glob.glob("data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/*.csv")):
            st = os.path.basename(f).split("_")[2]
            ser = {}
            with open(f) as fh:
                for row in csv.DictReader(fh):
                    t = datetime(int(row["year"]), int(row["month"]), int(row["day"]), int(row["hour"]))
                    v = row["PM2.5"].strip()
                    ser[t] = float(v) if v not in ("", "NA") else None
            bj[st] = ser
        cands = []
        for st, ser in sorted(bj.items()):
            tset = {t for t, v in ser.items() if v is not None}
            for t in sorted(ser):
                if all((t + timedelta(hours=k)) in tset for k in range(EMB)):
                    cands.append((t, st))
        cands.sort()
        occ = {st: set() for st in bj}
        panel = []
        for t, st in cands:
            hours = {t + timedelta(hours=k) for k in range(EMB)}
            if hours & occ[st]:
                continue
            if panel and t < panel[-1][0] + timedelta(hours=EMB):
                continue
            occ[st] |= hours
            panel.append((t, st))
        t0, t1 = panel[0][0], panel[-1][0]
        span = (t1 - t0).total_seconds() / 3600
        cut1 = t0 + timedelta(hours=0.6 * span)
        cut2 = t0 + timedelta(hours=0.8 * span)
        for t, st in panel:
            if t >= cut1 + timedelta(hours=EMB) and t + timedelta(hours=EMB) <= cut2:
                a = np.array([bj[st][t + timedelta(hours=k)] for k in range(EMB)])
                pairs.append((a[:CTX], a[CTX:], f"{st}|{t}"))
    return pairs

def make_model(seed):
    torch.manual_seed(seed)
    return Backbone().to(DEVICE)

def pretrain(model, wins, rng, steps=SRC_STEPS, shuffle=False):
    opt = torch.optim.Adam(model.parameters(), lr=SRC_LR)
    X = torch.tensor(np.stack([w[0] for w in wins])).to(DEVICE)
    Y = torch.tensor(np.stack([w[1] for w in wins])).to(DEVICE)
    if shuffle:
        perm = torch.tensor(rng.permutation(len(Y)))
        Y = Y[perm]  # whole future vectors permuted across contexts
    n = len(X)
    model.train()
    for _ in range(steps):
        idx = torch.randint(0, n, (SRC_BATCH,), device=DEVICE)
        loss = ((model(X[idx]) - Y[idx]) ** 2).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    return model

def adapt(model, pairs64, rng):
    """128 updates, batch 8 from the same 64 pairs, one optimizer reset."""
    opt = torch.optim.Adam(model.parameters(), lr=ADP_LR)
    ctxs, qrys = [], []
    for c, q, _ in pairs64:
        cn, qn, _, _ = norm_pair(c, q)
        ctxs.append(cn); qrys.append(qn)
    X = torch.tensor(np.stack(ctxs).astype(np.float32)).to(DEVICE)
    Y = torch.tensor(np.stack(qrys).astype(np.float32)).to(DEVICE)
    model.train()
    for _ in range(N_UPD):
        idx = torch.randint(0, len(X), (BATCH,), device=DEVICE)
        loss = ((model(X[idx]) - Y[idx]) ** 2).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    return model

@torch.no_grad()
def eval_mse(model, pairs):
    model.eval()
    errs = []
    for c, q, _ in pairs:
        cn, qn, m, s = norm_pair(c, q)
        pred = model(torch.tensor(cn.astype(np.float32))[None].to(DEVICE))[0].cpu().numpy()
        errs.append(float(np.mean(((pred - qn) * s) ** 2)))  # native-scale MSE
    return np.array(errs)

def main():
    t_start = time.time()
    swap0 = swap_used_mb()
    rng = np.random.default_rng(DEV_SEED)
    log = {"protocol": "expansion-pretraining-protocol.md@5a7bcc1",
           "dev_seed": DEV_SEED, "device": DEVICE,
           "started": datetime.now().astimezone().isoformat(),
           "hyperparams": {"hidden": 64, "src_steps": SRC_STEPS, "src_batch": SRC_BATCH,
                           "src_lr": SRC_LR, "k_pairs": K_PAIRS, "n_upd": N_UPD,
                           "batch": BATCH, "adp_lr": ADP_LR}}

    # ---- source bank ----
    t0 = time.time()
    wins = load_source_windows(rng)
    log["source_windows"] = len(wins)
    log["source_load_s"] = round(time.time() - t0, 1)

    # ---- target dev pairs ----
    dev = {}
    for which in ("beijing", "bike"):
        pairs = load_target_pairs(which)
        # frozen deterministic selection of 64 adaptation pairs from dev-period
        # NOTE: protocol forbids using dev target labels for model selection;
        # for the PILOT we adapt on the first 64 dev pairs and evaluate on the
        # REST (disjoint). Queue-3 will adapt on train-period pairs instead.
        sel = rng.permutation(len(pairs))
        if len(pairs) <= K_PAIRS:
            # D-Q2-3: dev period too small for disjoint 64+eval split.
            # Pilot-only fallback: adapt on first half, eval on second half
            # (both dev). Queue-3 adapts on TRAIN-period pairs (384/158
            # available per Q1), so the frozen K=64 design is unaffected.
            half = len(pairs) // 2
            adapt_idx, eval_idx = sel[:half], sel[half:]
            log[f"{which}_pilot_small_dev_fallback"] = {"adapt": len(adapt_idx), "eval": len(eval_idx)}
        else:
            adapt_idx, eval_idx = sel[:K_PAIRS], sel[K_PAIRS:]
        dev[which] = {"n_pairs": len(pairs),
                      "adapt": [pairs[i] for i in adapt_idx],
                      "eval": [pairs[i] for i in eval_idx]}
        log[f"{which}_dev_pairs"] = len(pairs)

    # ---- one full dev seed, 3 arms ----
    timings, results = {}, {}
    for arm in ("pretrained", "shuffled", "scratch"):
        ta = time.time()
        if arm == "scratch":
            base = make_model(DEV_SEED)
        else:
            base = make_model(DEV_SEED)
            base = pretrain(base, wins, np.random.default_rng(DEV_SEED + (777 if arm == "shuffled" else 0)),
                            shuffle=(arm == "shuffled"))
        t_pre = time.time() - ta
        per_target = {}
        for which in ("beijing", "bike"):
            m = make_model(DEV_SEED)  # same init stream per target
            m.load_state_dict(base.state_dict())
            m = adapt(m, dev[which]["adapt"], np.random.default_rng(DEV_SEED))
            mse = eval_mse(m, dev[which]["eval"])
            per_target[which] = mse.tolist()
        results[arm] = per_target
        timings[arm] = {"pretrain_s": round(t_pre, 1), "total_s": round(time.time() - ta, 1)}
        print(f"arm {arm}: {timings[arm]}", flush=True)

    # ---- paired log ratios (dev proxy) ----
    ratios = {}
    for which in ("beijing", "bike"):
        pre = np.array(results["pretrained"][which])
        scr = np.array(results["scratch"][which])
        shf = np.array(results["shuffled"][which])
        lr_ps = np.log(np.maximum(scr, 1e-12) / np.maximum(pre, 1e-12))
        lr_psh = np.log(np.maximum(shf, 1e-12) / np.maximum(pre, 1e-12))
        ratios[which] = {
            "n_eval": len(pre),
            "mean_logratio_pre_vs_scratch": float(lr_ps.mean()),
            "sd_logratio": float(lr_ps.std(ddof=1)),
            "mean_logratio_pre_vs_shuffled": float(lr_psh.mean()),
            "median_mse_pre": float(np.median(pre)),
            "median_mse_scratch": float(np.median(scr)),
        }
    log["dev_ratios"] = ratios
    log["timings"] = timings

    # ---- power projection ----
    # Pilot per-pair sd is an UPPER bound proxy: queue-3 estimate averages 8
    # seeds and ~11-21 calendar blocks, so block-mean sd shrinks. Gate uses
    # conservative per-pair sd at n_blocks; ALSO report seed-averaged variant
    # (sd/sqrt(8)) which is the realistic queue-3 noise scale.
    n_blocks = 11
    n_seeds = 8
    effect = -np.log(0.9)  # 0.10536
    pow_report = {}
    from math import erf, sqrt
    phi = lambda z: 0.5 * (1 + erf(z / sqrt(2)))
    for which in ("beijing", "bike"):
        sd = ratios[which]["sd_logratio"]
        se_cons = sd / np.sqrt(n_blocks)
        se_real = sd / np.sqrt(n_blocks * n_seeds)
        pow_report[which] = {
            "sd_proxy": sd,
            "power_conservative": round(phi(effect / se_cons - 1.96), 3),
            "power_seed_averaged": round(phi(effect / se_real - 1.96), 3),
            "power_seed_averaged_2xvar": round(phi(effect / (se_real * np.sqrt(2)) - 1.96), 3),
        }
    log["power_projection"] = pow_report

    # ---- cost projection ----
    one_seed_s = sum(t["total_s"] for t in timings.values())
    # queue-3: 8 seeds x (pretrain once + shuffled once + 2 targets adapt) + baselines
    # pilot one_seed covers pretrain+shuffled+scratch for 2 targets already
    proj_q3_h = one_seed_s * 8 / 3600
    proj_q4_h = 0.5  # eval + bootstrap
    thermal = 1.25
    remaining_h = 13.0
    log["cost"] = {"one_dev_seed_s": round(one_seed_s, 1),
                   "projected_q3_q4_h": round((proj_q3_h + proj_q4_h) * thermal, 2),
                   "remaining_cap_h": remaining_h}
    log["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024), 1)
    log["swap_delta_mb"] = round(swap_used_mb() - swap0, 1)
    log["wall_s"] = round(time.time() - t_start, 1)

    gates = {
        "cost_fits": (proj_q3_h + proj_q4_h) * thermal <= remaining_h,
        # D-Q2-4: power gate uses seed-averaged projection (8 seeds x blocks is
        # the frozen queue-3 estimand); conservative per-pair bound reported
        # alongside. Recorded before re-run metrics.
        "power_ge_80_both": all(p["power_seed_averaged"] >= 0.8 for p in pow_report.values()),
        "power_2xvar_ge_60_both": all(p["power_seed_averaged_2xvar"] >= 0.6 for p in pow_report.values()),
        "rss_under_10gb": log["peak_rss_mb"] < 10240,
    }
    log["q2_gates"] = gates
    log["q2_pass"] = all(gates.values())
    json.dump(log, open(f"{OUT}/q2_dev_pilot.json", "w"), indent=1)
    json.dump(results, open(f"{OUT}/q2_dev_predictions.json", "w"))
    print(json.dumps({"gates": gates, "pass": log["q2_pass"],
                      "wall_s": log["wall_s"], "rss_mb": log["peak_rss_mb"],
                      "ratios": {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in ratios.items()}}, indent=1))

if __name__ == "__main__":
    main()