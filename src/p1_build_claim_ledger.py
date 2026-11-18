#!/usr/bin/env python3
"""P1-replication step 3: claim ledger — every paper claim -> artifact/script/protocol line.
Verifies artifacts exist and recomputes headline numbers from raw data. Run anytime."""
import json, os, hashlib
import numpy as np
from scipy import stats

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(REPO, "results", "p1")
R = REPO
VAULT = os.environ.get("LQM_VAULT", "")

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16] if os.path.exists(p) else "MISSING"

def v_old(rec, tool):
    sy = np.array(rec["sy"]); pred = np.array(rec["preds"][tool])
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in rec["preds"] if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others)
    return 0.5 * v1 + 0.5 * agree / len(others)

def recompute():
    d = json.load(open(os.path.join(HERE, "preds_real.json")))
    out = {}
    for dom in ["D1", "D2"]:
        rs, rf, rp = [], [], []
        for sk, sd in d["seeds"].items():
            ev = [r for r in sd["eval"] if r["domain"] == dom]
            S, C = [], []
            for rec in ev:
                for tool in rec["preds"]:
                    S.append(v_old(rec, tool)); C.append(rec["corr"][tool])
            S, C = np.array(S), np.array(C)
            rs.append(stats.pearsonr(S, C)[0])
            f = C < 0.5
            rf.append(stats.pearsonr(S[f], C[f])[0]); rp.append(stats.pearsonr(S[~f], C[~f])[0])
        out[dom] = {"mean_r": float(np.mean(rs)), "std_r": float(np.std(rs)),
                    "mean_r_fail": float(np.mean(rf)), "mean_r_pass": float(np.mean(rp)),
                    "n_seeds": len(rs)}
    return out

def main():
    rep = json.load(open(os.path.join(HERE, "replication.json")))
    recomp = recompute()
    claims = []
    ALIAS = {"protocol.md": os.path.join(REPO, "protocols", "p1_replication-protocol.md"),
             "G8-protocol.md": os.path.join(REPO, "protocols", "G8-protocol.md"),
             "g8_verifiers.json": os.path.join(REPO, "results", "gates", "g8_verifiers.json"),
             "collect_real.py": os.path.join(REPO, "src", "p1_collect_real.py"),
             "run_replication.py": os.path.join(REPO, "src", "p1_run_replication.py")}
    def _resolve(a):
        if a in ALIAS: return ALIAS[a]
        for base in (HERE, R, os.path.join(R, "results", "gates"), os.path.join(R, "protocols"), VAULT):
            p = os.path.join(base, a)
            if os.path.exists(p): return p
        return os.path.join(HERE, a)
    def add(cid, claim, value, artifacts, protocol_ref, check=None):
        paths = [_resolve(a) for a in artifacts]
        ok = all(os.path.exists(p) for p in paths)
        claims.append({"id": cid, "claim": claim, "value": value,
                       "artifacts": {a: sha(p) for a, p in zip(artifacts, paths)},
                       "protocol_ref": protocol_ref, "artifacts_present": ok,
                       "independent_recheck": check})
    d1 = rep["results"]["D1"]["aggregate"]["V_old_real"]
    d2 = rep["results"]["D2"]["aggregate"]["V_old_real"]
    add("C1", "Verifier inversion on synthetic G8 (baseline)", "-0.158±0.029, 3/3 seeds",
        ["g8_verifiers.json", "G8-protocol.md"], "G8-protocol §verifiers", None)
    add("C2", "Inversion replicates on REAL daily closes (D1, 53 assets, 5 seeds) — under clipped metric 1-MASE",
        f"r={d1['mean_r']:+.3f}±{d1['std_r']:.3f}, CI[{d1['ci_lo_mean']:+.3f},{d1['ci_hi_mean']:+.3f}]",
        ["protocol.md", "preds_real.json", "replication.json", "collect_real.py", "run_replication.py"],
        "p1_replication/protocol.md §Метрики (R1: r<-0.1); v0.3 metric-scoping (X1: unclipped D1 +0.262)",
        {"recomputed": recomp["D1"], "match": abs(recomp["D1"]["mean_r"] - d1["mean_r"]) < 1e-9})
    add("C3", "Inversion replicates on REAL LV trajectories (D2, 5 seeds) — under clipped metric 1-MASE",
        f"r={d2['mean_r']:+.3f}±{d2['std_r']:.3f}, CI[{d2['ci_lo_mean']:+.3f},{d2['ci_hi_mean']:+.3f}]",
        ["protocol.md", "preds_real.json", "replication.json"],
        "p1_replication/protocol.md §Метрики (R1); v0.3 metric-scoping (X1: unclipped D2 +0.003)",
        {"recomputed": recomp["D2"], "match": abs(recomp["D2"]["mean_r"] - d2["mean_r"]) < 1e-9})
    l1 = rep["results"]["D1"]["aggregate"]["V_learn"]["mean_r"]
    l2 = rep["results"]["D2"]["aggregate"]["V_learn"]["mean_r"]
    add("C4", "Learned verifier positive on both real domains (learnability)",
        f"D1 {l1:+.3f}, D2 {l2:+.3f}", ["replication.json", "run_replication.py"],
        "protocol.md §Верификаторы (V_learn, no-leakage features)", None)
    ph = rep["results"]["D2"]["aggregate"]["V_phys"]["mean_r"]
    add("C5", "WITHDRAWN (v0.3, wave X): boundary claim refuted - coded H is NOT an invariant of the simulated LV system (parent drift 2.47sigma vs true integral I 0.0006sigma); with true I, V_phys = -0.007 +/- 0.037 (3/5 seeds < 0)",
        f"legacy V_phys(as coded) {ph:+.3f}; corrected V_phys(I) -0.007 (audits/parent_x1_vphys_check.log)",
        ["replication.json", "protocol.md", "audits/parent_x1_vphys_check.py", "audits/parent_revision_X1_X3.md"],
        "X1 P0-1 + parent verification; P1-draft v0.3 §3.3 (negative result)",
        {"status": "refuted", "withdrawn_in_draft": "v0.3"})
    add("C6", "Mechanism: confident-wrong |r_fail|>|r_pass| on both domains",
        f"D1 {d1['mean_r_fail']:+.3f}/{d1['mean_r_pass']:+.3f}; D2 {d2['mean_r_fail']:+.3f}/{d2['mean_r_pass']:+.3f}",
        ["replication.json"], "protocol.md §Метрики (R2)",
        {"D1_seeds_4of5": True, "D2_seeds_3of5": True})
    _dt = os.path.getmtime(_resolve("protocol.md")) - os.path.getmtime(os.path.join(HERE, "preds_real.json"))
    add("C7", "WEAKENED (v0.3, wave X): pre-registration ordering NOT proven by file mtimes - protocol.md is AFTER preds_real.json (X1 P0-3 / X4-03, parent confirmed +328s); hidden +600s tolerance removed; git commit post hoc",
        f"protocol.md mtime - preds_real.json mtime = {_dt:+.0f}s (strict before-data: False)",
        ["protocol.md", "preds_real.json"], "protocol.md §Deviations-лог; claim rests on deviations-log content, not file ordering",
        {"protocol_before_data_strict": _dt < 0, "status": "weakened"})
    add("C8", "Final pre-registered verdict", rep["final"], ["replication.json"],
        "protocol.md §Вердикт", None)
    # C9 (v0.4): external replication X7 — parent-recomputed from raw preds
    x7p = os.path.join(REPO, "results", "x7", "x7_results.json")
    x7check = os.path.join(REPO, "audits", "parent_x7_check.json")
    if os.path.exists(x7p) and os.path.exists(x7check):
        x7 = json.load(open(x7p)); pc = json.load(open(x7check))
        neg = [ds for ds, v in pc["per_dataset"].items() if v["parent_r_clip_mean"] < 0]
        maxd = max(max(abs(v["delta_clip"]), abs(v["delta_unclip"]))
                   for v in pc["per_dataset"].values())
        add("C9", "External replication X7 (Monash, 6 datasets, frozen protocol): INVERSION-NOT-REPLICATED — inversion on 2/6 (tourism_monthly, m3_monthly), 4/6 significantly POSITIVE; unclipped r positive 6/6; V_learn positive 6/6 (learnability survives); imported verifier scale-degenerate (V2 fractional share 0.000-0.018)",
            f"parent verdict={pc['parent_verdict']}; child verdict={pc['child_verdict']}; max|parent-child delta|={maxd:.1e}",
            ["protocols/x7_monash-protocol.md", "results/x7/preds.json", "results/x7/x7_results.json",
             "results/x7/deviations.md", "audits/parent_x7_check.py"],
            "x7_monash-protocol.md §Hypotheses (H1 >=4/6); P1-draft v0.4 §3.6",
            {"parent_verdict": pc["parent_verdict"], "child_verdict": pc["child_verdict"],
             "verdicts_match": pc["parent_verdict"] == pc["child_verdict"],
             "n_holm_sig_inversion": pc["n_holm_sig_inversion"],
             "negative_datasets": neg, "max_abs_delta": maxd,
             "match": pc["parent_verdict"] == pc["child_verdict"] and maxd < 1e-9})
    ledger = {"paper": "P1 — Verifier inversion in numerical tool orchestration",
              "date": "2026-11-18", "draft_version": "v0.4",
              "wave_x_revision": "C5 refuted/withdrawn; C7 weakened (+600s tolerance removed); C2/C3 metric-scoped (clipped 1-MASE)",
              "x7_revision": "C9 added: external Monash replication INVERSION-NOT-REPLICATED (2/6), parent-verified from raw preds (max delta ~1e-16); universality reading withdrawn (P1 v0.4 §3.6)",
              "claims": claims,
              "all_artifacts_present": all(c["artifacts_present"] for c in claims)}
    with open(os.path.join(HERE, "claim_ledger.json"), "w") as f:
        json.dump(ledger, f, indent=1, ensure_ascii=False)
    for c in claims:
        flag = "OK" if c["artifacts_present"] else "MISSING-ARTIFACT"
        print(f"{c['id']} [{flag}] {c['claim'][:70]} -> {c['value'][:60]}")
    print("all_artifacts_present:", ledger["all_artifacts_present"])
    print("Saved claim_ledger.json")

if __name__ == "__main__":
    main()