"""Parent recheck of the two post-hoc R1 descriptive audits (C14 support).

Deterministic: re-runs parent_r1_placebo_minus_x.py (frozen choices +
shipped per-task d.npz only; no raw caches needed) and compares every
seed_mean delta/CI against the shipped JSON. The absolute-levels audit
needs eval preds caches (regenerable, excluded from supplementary); its
shipped JSON is checked for structure/consistency only here.
B03 (user decision 2026-12-19): S2 is excluded from the public delivery;
strata absent from r1_result.json are skipped (local full run: 48 OK —
the local placebo JSON is regenerated without S2; stripped archive: 40 OK,
3 strata x 12 + 4 global). Exit 0 iff all match.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
fails = []


def check(name, cond, detail=""):
    print(("OK   " if cond else "FAIL ") + name + (" " + detail if detail else ""))
    if not cond:
        fails.append(name)


def main():
    shipped_p = ROOT / "audits" / "parent_r1_placebo_minus_x.json"
    shipped = json.loads(shipped_p.read_text())
    before = shipped_p.read_bytes()
    r = subprocess.run([PY, str(ROOT / "audits" / "parent_r1_placebo_minus_x.py")],
                       capture_output=True, text=True, cwd=str(ROOT))
    check("contrast-script-exit0", r.returncode == 0, r.stderr[-200:] if r.returncode else "")
    after = json.loads(shipped_p.read_text())
    check("contrast-json-deterministic", before == shipped_p.read_bytes())
    for s, v in shipped["strata"].items():
        a = after["strata"][s]["seed_mean"]
        b = v["seed_mean"]
        for k in ("delta", "ci_lo", "ci_hi"):
            check(f"contrast:{s}:{k}", abs(a[k] - b[k]) < 1e-12,
                  f"{a[k]:.6f} vs {b[k]:.6f}")
        check(f"contrast:{s}:ci-spans-zero", a["ci_lo"] < 0 < a["ci_hi"])
    # absolute-levels JSON: structure + direction consistency with r1_result
    abs_p = ROOT / "audits" / "parent_r1_absolute_levels.json"
    ab = json.loads(abs_p.read_text())
    res = json.loads((ROOT / "results" / "r1" / "r1_result.json").read_text())
    for s in ("S1", "S2", "S3", "S4"):
        if s not in res["strata"]:  # B03: S2 not shipped in the archive
            continue
        v = ab["strata"][s]
        arms = v["cluster_balanced_arms"]
        check(f"abs:{s}:arms-present", set(arms) == {"XV", "X", "placebo"})
        check(f"abs:{s}:best-fixed-named", v["best_fixed"] in v["cluster_balanced_fixed"])
        bf = v["cluster_balanced_fixed"][v["best_fixed"]]
        check(f"abs:{s}:best-fixed-is-max",
              abs(bf - max(v["cluster_balanced_fixed"].values())) < 1e-12)
        check(f"abs:{s}:gap-consistent",
              abs(v["XV_minus_best_fixed_cb"] - (arms["XV"] - bf)) < 1e-9)
        # XV-X direction must agree with the verdict-bearing delta sign
        d = res["strata"][s]["delta"]["X"]
        check(f"abs:{s}:xv-x-sign", (arms["XV"] - arms["X"] > 0) == (d > 0),
              f"{arms['XV'] - arms['X']:+.4f} vs delta {d:+.5f}")
    # blindness-hygiene JSON: structure + conclusion consistency (raw caches
    # regenerable, excluded from supplementary; checked structurally here)
    bh_p = ROOT / "audits" / "parent_r1_blindness_hygiene.json"
    if bh_p.exists():
        bh = json.loads(bh_p.read_text())
        check("blindness:finding-confirmed", bh.get("finding_confirmed") is True)
        check("blindness:no-influence-demonstrated",
              bh.get("no_influence_on_choices_demonstrated") is True)
        for s in ("S1", "S2", "S3", "S4"):
            if s not in res["strata"]:  # B03: S2 not shipped
                continue
            v = bh["strata"][s]
            check(f"blindness:{s}:eval-query-all",
                  v["eval_with_query"] == v["eval_n"])
            check(f"blindness:{s}:feats-query-free",
                  v["eval_feats_rebuild_without_query_max_abs_diff"] == 0.0)
            check(f"blindness:{s}:labels-train-only",
                  not v["dev_labels_cache_exists"] and not v["eval_labels_cache_exists"])
    print("ALL OK" if not fails else f"FAILURES: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()