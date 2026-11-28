import os
#!/usr/bin/env python3
"""X4 audit: verify D1 train/eval window overlap (leakage check) by replaying
the EXACT start-selection logic from p1_collect_real.py on the live candles."""
import glob, os, json
import numpy as np

CANDLES = os.path.join(os.environ.get("SCREENER_DATA", os.path.expanduser("~/crypto-screener/data")), "candles")
K, M = 32, 16
N_SEEDS = 5

# mirror load_d1_assets
def load_d1_assets():
    prio = {"binance": 0, "bybit": 1, "okx": 2}
    best = {}
    for f in glob.glob(CANDLES + "/*/*_1d.json"):
        ex = f.split("/")[-2]
        sym = os.path.basename(f).replace("_1d.json", "")
        base = sym.replace("-USDT-SWAP", "").replace("USDT", "")
        if base not in best or prio.get(ex, 9) < prio.get(best[base][0], 9):
            best[base] = (ex, f)
    assets = {}
    for base, (ex, f) in sorted(best.items()):
        d = json.load(open(f))
        bars = d if isinstance(d, list) else d.get("bars", d.get("candles", []))
        closes = {}
        for b in bars:
            if isinstance(b, dict):
                ts = b.get("ts", b.get("open_time", b.get("t"))); c = b.get("close", b.get("c"))
            else:
                ts, c = b[0], b[4]
            ts = int(ts); ts = ts // 1000 if ts > 10**12 else ts
            closes[ts // 86400] = float(c)
        days = sorted(closes)
        runs, cur = [], [days[0]]
        for a, b in zip(days, days[1:]):
            if b == a + 1: cur.append(b)
            else: runs.append(cur); cur = [b]
        runs.append(cur)
        long_runs = [r for r in runs if len(r) >= K + M + 10]
        if long_runs:
            assets[base] = {"exchange": ex, "runs": long_runs}
    return assets

assets = load_d1_assets()
print(f"assets with long runs: {len(assets)}")

# mirror collect_split start-selection (D1 only)
tot_overlap_ev_tr = 0
tot_asset_seeds = 0
max_overlap_frac = 0.0
examples = []
for seed in range(N_SEEDS):
    rng_tr = np.random.default_rng(seed * 7919 + 0)
    rng_ev = np.random.default_rng(seed * 7919 + 104729)
    for base, info in assets.items():
        for run_i, series in enumerate(info["runs"]):
            max_start = len(series) - (K + M)
            if max_start < 1: continue
            tr_starts = rng_tr.choice(max_start + 1, size=min(2, max_start + 1), replace=False)
            ev_starts = rng_ev.choice(max_start + 1, size=min(1, max_start + 1), replace=False)
            for es in ev_starts:
                ev_rng = (es, es + K + M)
                for tss in tr_starts:
                    tr_rng = (tss, tss + K + M)
                    # overlap length
                    lo = max(ev_rng[0], tr_rng[0]); hi = min(ev_rng[1], tr_rng[1])
                    ov = max(0, hi - lo)
                    if ov > 0:
                        tot_overlap_ev_tr += 1
                        max_overlap_frac = max(max_overlap_frac, ov / (K + M))
                        if len(examples) < 8:
                            examples.append((seed, base, run_i, int(tss), int(es), ov, len(series)))
                    break  # count once per eval window
            tot_asset_seeds += 1

print(f"asset-run-seed cells: {tot_asset_seeds}")
print(f"eval windows overlapping a train window (same asset, same seed): {tot_overlap_ev_tr} "
      f"({100*tot_overlap_ev_tr/tot_asset_seeds:.1f}%)")
print(f"max overlap fraction vs window ({K+M}=48): {max_overlap_frac:.2%}")
print("examples (seed, base, run, train_start, eval_start, overlapped_days, run_len):")
for e in examples:
    print("  ", e)