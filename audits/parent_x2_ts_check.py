#!/usr/bin/env python3
"""Parent recheck of X2 ts-sensitivity completion (X9 §7 tail 6).
Deterministic recomputation from shipped JSON — no training.
Verifies: (1) seed1 reproduces original X2 probe (21.46/4.12 from revin_out.log);
(2) RevIN reduces NL MASE on all 4 seeds but stays >1; (3) lr-sweep shows NO
undertraining (higher lr / more epochs => worse). DIAGNOSTIC ONLY — does NOT
re-adjudicate frozen G0v3 verdicts.
"""
import json, os, sys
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


BASE = _LQM_ROOT
SRC = f"{BASE}/audits/x2_scripts/x2_ts_sensitivity.json"
# Original X2 RevIN probe stdout (audits/x2_scripts/revin_out.log), seed1 split1:
ORIG_RAW_S1 = 21.46
ORIG_REV_S1 = 4.12


def main():
    d = json.load(open(SRC))
    rev = d["revin"]
    lr = d["lr_ts"]
    checks = {}

    # (1) seed1 reproduces original X2 probe to 2dp (log precision)
    s1 = rev["1"]
    checks["seed1_matches_orig_X2"] = (
        round(s1["raw"], 2) == ORIG_RAW_S1 and round(s1["revin"], 2) == ORIG_REV_S1
    )
    checks["seed1_raw_delta"] = abs(s1["raw"] - ORIG_RAW_S1)
    checks["seed1_revin_delta"] = abs(s1["revin"] - ORIG_REV_S1)

    # (2) RevIN reduces on all seeds, stays >1 (confound partial, not eliminated)
    ratios = {s: rev[s]["raw"] / rev[s]["revin"] for s in rev}
    checks["revin_reduces_all"] = all(rev[s]["revin"] < rev[s]["raw"] for s in rev)
    checks["revin_all_gt1"] = all(rev[s]["revin"] > 1.0 for s in rev)
    checks["revin_ratio_min"] = min(ratios.values())
    checks["revin_ratio_max"] = max(ratios.values())
    checks["revin_n_seeds"] = len(rev)

    # (3) lr-sweep: deterministic base + monotonic worsening + epochs120 worse
    checks["lr_base_eq_seed1raw"] = abs(lr["0.0003"] - s1["raw"]) < 1e-9
    checks["lr_higher_worse"] = lr["0.001"] > lr["0.0003"] and lr["0.003"] > lr["0.001"]
    checks["epochs120_worse"] = lr["epochs120"] > lr["0.0003"]

    ok = (
        checks["seed1_matches_orig_X2"]
        and checks["revin_reduces_all"]
        and checks["revin_all_gt1"]
        and checks["revin_n_seeds"] == 4
        and checks["lr_base_eq_seed1raw"]
        and checks["lr_higher_worse"]
        and checks["epochs120_worse"]
    )
    out = {"source": SRC, "checks": checks, "ALL_PASS": ok,
           "verdict_scope": "DIAGNOSTIC — frozen G0v3 verdicts unchanged"}
    print(json.dumps(out, indent=1))
    print(f"\nPARENT X2-TS-SENSITIVITY CHECK: {'PASS' if ok else 'FAIL'}")
    print(f"  RevIN reduction range: {checks['revin_ratio_min']:.2f}x - {checks['revin_ratio_max']:.2f}x (all seeds, MASE stays >1)")
    print(f"  seed1 vs orig X2: raw |Δ|={checks['seed1_raw_delta']:.4f}, revin |Δ|={checks['seed1_revin_delta']:.4f}")
    print(f"  lr-sweep: NO undertraining (higher lr / epochs120 worse)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
