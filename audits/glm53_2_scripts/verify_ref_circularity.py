#!/usr/bin/env python3
"""G53-2 §5c: AR(3) reference circularity for V_learn.
Check: is arima one of the 5 pool tools? If ref == arima tool pred, then
V_ref score and pstats[2] contain the arima tool's own prediction for its row,
and for other tools it is 'distance to competitor'. Correlate |pred - ref| with
|pred - qy| (MASE) to see how close the proxy is to the truth."""
import json
import numpy as np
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


R = _LQM_ROOT
d = json.load(open(R + "/results/p1/preds_real.json"))

def arima_ref(sx, sy, qx, p=3):
    order = np.argsort(sx[:, 0]); y = sy[order]
    if len(y) <= p: return np.full(len(qx), y.mean())
    X = np.array([y[i:i+p] for i in range(len(y)-p)]); Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    hist = list(y[-p:]); out = np.zeros(len(qx))
    for qi in np.argsort(qx[:, 0]):
        nxt = float(np.dot(hist[-p:], w)); out[qi] = nxt; hist.append(nxt)
    return out

for dom in ("D1", "D2"):
    dd, dr, dc = [], [], []
    for si in range(5):
        for rec in [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == dom]:
            sx, sy, qx = np.array(rec["sx"]), np.array(rec["sy"]), np.array(rec["qx"])
            ref = arima_ref(sx, sy, qx)
            qy = np.array(rec["qy"])
            for tool in sorted(rec["preds"]):
                pred = np.array(rec["preds"][tool])
                dd.append(np.abs(pred - ref).mean())          # proxy residual
                dr.append(np.abs(pred - qy).mean())           # true residual
                dc.append(rec["corr"][tool])
    dd, dr, dc = map(np.array, (dd, dr, dc))
    print(f"{dom}: r(proxy |pred-ref|, true |pred-qy|) = {np.corrcoef(dd, dr)[0,1]:+.4f}; r(proxy, corr) = {np.corrcoef(dd, dc)[0,1]:+.4f}")
    # per-tool: check ref == arima pred bit-exact
    rec0 = [r for r in d["seeds"]["seed0"]["eval"] if r["domain"] == dom][0]
    sx, sy, qx = np.array(rec0["sx"]), np.array(rec0["sy"]), np.array(rec0["qx"])
    ref = arima_ref(sx, sy, qx)
    print(f"  ref == arima pred (bit-exact, first task): {np.allclose(ref, rec0['preds']['arima'])}")
