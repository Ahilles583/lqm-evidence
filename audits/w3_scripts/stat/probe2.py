"""W3-stat probe 2: structures of x7/gates/p2/p3 artifacts."""
import json, os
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
J = lambda p: json.load(open(os.path.join(R, p)))

d = J("results/p1/preds_real.json")
ev2 = [r for r in d["seeds"]["seed0"]["eval"] if r["domain"] == "D2"]
print("D2 eval n seed0:", len(ev2), "keys:", list(ev2[0].keys()))
print("D2 rec sample (no arrays):", {k: v for k, v in ev2[0].items() if not isinstance(v, (list, dict))})
print("D2 corr sample:", ev2[0]["corr"])
print("D2 meta keys:", list(ev2[0].get("meta", {}).keys()))
ev1 = [r for r in d["seeds"]["seed0"]["eval"] if r["domain"] == "D1"]
print("D1 eval n seed0:", len(ev1), "asset sample:", ev1[0]["asset"], "corr:", ev1[0]["corr"])

x7 = J("results/x7/preds.json")
print("\n=== x7 preds:", type(x7).__name__, list(x7.keys())[:10] if isinstance(x7, dict) else len(x7))
if isinstance(x7, dict):
    for k, v in list(x7.items())[:3]:
        print(k, type(v).__name__, len(v) if isinstance(v, (list, dict)) else v)
        if isinstance(v, dict):
            for k2, v2 in list(v.items())[:3]:
                print("  ", k2, type(v2).__name__, len(v2) if isinstance(v2, (list, dict)) else str(v2)[:80])
                if isinstance(v2, list) and v2 and isinstance(v2[0], dict):
                    print("    rec keys:", list(v2[0].keys()))
                    print("    rec scalars:", {k3: v3 for k3, v3 in v2[0].items() if not isinstance(v3, (list, dict))})
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            print("  rec keys:", list(v[0].keys()))
            print("  rec scalars:", {k3: v3 for k3, v3 in v[0].items() if not isinstance(v3, (list, dict))})

xr = J("results/x7/x7_results.json")
print("\n=== x7_results keys:", list(xr.keys()))
def brief(o, d=0, md=2):
    pad = "  " * d
    if isinstance(o, dict):
        for k, v in list(o.items())[:12]:
            if isinstance(v, (dict, list)) and d < md:
                print(f"{pad}{k}: {type(v).__name__}[{len(v)}]"); brief(v, d+1, md)
            else:
                print(f"{pad}{k}: {str(v)[:90]}")
brief(xr)

print("\n=== g0v3.json"); brief(J("results/gates/g0v3.json"), md=3)
print("\n=== g0v3_verdict.json"); brief(J("results/gates/g0v3_verdict.json"), md=2)
print("\n=== p2_tables keys:", list(J("paper/p2_tables.json").keys()))
