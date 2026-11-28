#!/usr/bin/env python3
"""G53-2 §2b: reproduce child x4_d1_overlap.py EXACTLY (with its `break` counting bug)
vs a correct count. Child script counts 'once per eval window' via break AFTER FIRST
train window only -> undercounts overlap when first train window doesn't overlap
but second does."""
import glob, os, json
import numpy as np

CANDLES = os.path.join(os.environ.get("SCREENER_DATA", os.path.expanduser("~/crypto-screener/data")), "candles")
K, M = 32, 16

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
        d2 = json.load(open(f))
        bars = d2 if isinstance(d2, list) else d2.get("bars", d2.get("candles", []))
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
            assets[base] = long_runs
    return assets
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


d = json.load(open(os.path.join(_LQM_ROOT, "results/p1/preds_real.json")))
shipped_assets = sorted({r["asset"] for r in d["seeds"]["seed0"]["eval"] if r["domain"] == "D1"})

assets = load_d1_assets()
res = {}
for mode in ("child_break", "correct"):
    tot_cells = 0; tot_ov = 0
    for seed in range(5):
        rng_tr = np.random.default_rng(seed * 7919 + 0)
        rng_ev = np.random.default_rng(seed * 7919 + 104729)
        for base in shipped_assets:
            if base not in assets: continue
            for series in assets[base]:
                ms = len(series) - (K + M)
                if ms < 1: continue
                tr = rng_tr.choice(ms + 1, size=min(2, ms + 1), replace=False)
                ev = rng_ev.choice(ms + 1, size=min(1, ms + 1), replace=False)
                tot_cells += 1
                es = int(ev[0])
                if mode == "child_break":
                    # EXACT child logic: check only FIRST train window (break inside loop after first)
                    tss = int(tr[0])
                    lo = max(es, tss); hi = min(es + K + M, tss + K + M)
                    if max(0, hi - lo) > 0:
                        tot_ov += 1
                else:
                    for tss in tr:
                        lo = max(es, int(tss)); hi = min(es + K + M, int(tss) + K + M)
                        if max(0, hi - lo) > 0:
                            tot_ov += 1
                            break
    res[mode] = (tot_cells, tot_ov)
    print(f"{mode}: cells {tot_cells}, overlap {tot_ov} ({100*tot_ov/tot_cells:.1f}%)")

# Also with all 61 live assets (not only shipped 53)
print("--- with ALL live assets (61) ---")
for mode in ("child_break", "correct"):
    tot_cells = 0; tot_ov = 0
    for seed in range(5):
        rng_tr = np.random.default_rng(seed * 7919 + 0)
        rng_ev = np.random.default_rng(seed * 7919 + 104729)
        for base, runs in assets.items():
            for series in runs:
                ms = len(series) - (K + M)
                if ms < 1: continue
                tr = rng_tr.choice(ms + 1, size=min(2, ms + 1), replace=False)
                ev = rng_ev.choice(ms + 1, size=min(1, ms + 1), replace=False)
                tot_cells += 1
                es = int(ev[0])
                if mode == "child_break":
                    tss = int(tr[0])
                    lo = max(es, tss); hi = min(es + K + M, tss + K + M)
                    if max(0, hi - lo) > 0: tot_ov += 1
                else:
                    for tss in tr:
                        lo = max(es, int(tss)); hi = min(es + K + M, int(tss) + K + M)
                        if max(0, hi - lo) > 0:
                            tot_ov += 1; break
    print(f"{mode}: cells {tot_cells}, overlap {tot_ov} ({100*tot_ov/tot_cells:.1f}%)")
