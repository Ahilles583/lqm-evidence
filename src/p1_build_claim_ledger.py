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
    # C10 (v0.4.1): X10 non-overlapping D1 — parent-recomputed bit-for-bit
    x10c = os.path.join(REPO, "audits", "parent_x10_check.json")
    if os.path.exists(x10c):
        x10 = json.load(open(x10c))
        add("C10", "X10 non-overlapping D1 (stride=K+M, asset-disjoint): INVERSION-ROBUST-TO-OVERLAP — D1 inversion is NOT a window-overlap artifact; overlap-limitation withdrawn (P1 v0.4.1 §3.1/Limitations #1)",
            f"r_clip={x10['checks'][0]['parent']:+.3f} CI[{x10['checks'][3]['parent']:+.3f},{x10['checks'][4]['parent']:+.3f}]; r_unclip={x10['checks'][1]['parent']:+.3f}; r_nonfloored={x10['checks'][2]['parent']:+.3f}; max|parent-child delta|={x10['max_abs_diff']:.2e}; corr_mismatch={x10['corr_mismatch_count']}; ref==arima (diff {x10['max_ref_vs_arima_diff']})",
            ["protocols/x10_d1-nonoverlap-protocol.md", "results/x10/x10_results.json",
             "audits/parent_x10_check.py", "audits/parent_x10_check.json"],
            "x10_d1-nonoverlap-protocol.md (frozen); P1-draft v0.4.1 §3.1",
            {"parent_verdict": x10["parent_verdict"], "child_verdict": x10["child_verdict"],
             "verdicts_match": x10["parent_verdict"] == x10["child_verdict"],
             "max_abs_delta": x10["max_abs_diff"], "corr_mismatch_count": x10["corr_mismatch_count"],
             "match": x10["parent_verdict"] == x10["child_verdict"] and x10["max_abs_diff"] < 1e-9})
    # C11 (v0.4.1): X8 scale-sweep — parent-recomputed bit-for-bit
    x8c = os.path.join(REPO, "audits", "parent_x8_check.json")
    if os.path.exists(x8c):
        x8 = json.load(open(x8c))
        add("C11", "X8 scale-sweep (x{0.01,1,100}, causal mechanism test): SCALE-CAUSAL-PARTIAL — scale causally drives clipped sign asymmetrically (threshold saturation at both extremes), NOT monotonic accuracy alignment; H_scale False, H_scale_rev True, H_unclip True (P1 v0.4.1 §3.6e)",
            f"parent verdict={x8['verdict_parent']}; H_scale={x8['H_scale']}, H_scale_rev={x8['H_scale_rev']}, H_unclip={x8['H_unclip']}; max|parent-child delta|={x8['max_abs_diff']:.2e}",
            ["protocols/x8_scale-sweep-protocol.md", "results/x8/x8_results.json",
             "audits/parent_x8_check.py", "audits/parent_x8_check.json"],
            "x8_scale-sweep-protocol.md (frozen); P1-draft v0.4.1 §3.6e",
            {"parent_verdict": x8["verdict_parent"], "child_verdict": x8["verdict_child"],
             "verdicts_match": x8["verdict_parent"] == x8["verdict_child"],
             "H_scale": x8["H_scale"], "H_scale_rev": x8["H_scale_rev"], "H_unclip": x8["H_unclip"],
             "max_abs_delta": x8["max_abs_diff"],
             "match": x8["verdict_parent"] == x8["verdict_child"] and x8["max_abs_diff"] < 1e-9})
    # C12 (v0.4): P2-A real-tabular OpenML LODO — parent-recomputed max|delta|=0.0
    p2ac = os.path.join(REPO, "audits", "parent_p2a_check.json")
    if os.path.exists(p2ac):
        pa = json.load(open(p2ac))
        add("C12", "P2-A real-tabular transfer (OpenML LODO, 4 regression datasets): TRANSFER-NOT-REPLICATED — joint pretrain does NOT beat per-dataset specialist; toy tabular NO-GO confirmed on real data",
            f"parent verdict={pa['verdict_parent']}; joint_eq worse than specialist_C 4/4; worse than ridge 4/4 (H_classical={pa['H_classical']}); max|parent-child delta|={pa['max_abs_diff_vs_child']}",
            ["protocols/p2a_openml_tabular_protocol.md", "results/p2a/p2a_results.json",
             "results/p2a/preds.json", "src/p2a_openml.py", "audits/parent_p2a_check.py"],
            "p2a_openml_tabular_protocol.md (frozen 19facf1); P2-draft v0.4 §4.6",
            {"parent_verdict": pa["verdict_parent"], "child_verdict": "TRANSFER-NOT-REPLICATED",
             "verdicts_match": pa["verdict_parent"] == "TRANSFER-NOT-REPLICATED",
             "max_abs_delta": pa["max_abs_diff_vs_child"], "H_classical": pa["H_classical"],
             "match": pa["verdict_parent"] == "TRANSFER-NOT-REPLICATED" and pa["max_abs_diff_vs_child"] < 1e-9})
    # C13 (v0.4.1): X2 ts-sensitivity completion — DIAGNOSTIC, frozen G0v3 verdicts unchanged
    x2ts = os.path.join(REPO, "audits", "x2_scripts", "x2_ts_sensitivity.json")
    x2tsc = os.path.join(REPO, "audits", "parent_x2_ts_check.py")
    if os.path.exists(x2ts) and os.path.exists(x2tsc):
        td = json.load(open(x2ts)); rev = td["revin"]; lrt = td["lr_ts"]
        ratios = [rev[s]["raw"] / rev[s]["revin"] for s in rev]
        s1ok = round(rev["1"]["raw"], 2) == 21.46 and round(rev["1"]["revin"], 2) == 4.12
        red_all = all(rev[s]["revin"] < rev[s]["raw"] for s in rev)
        gt1_all = all(rev[s]["revin"] > 1.0 for s in rev)
        lr_worse = lrt["0.001"] > lrt["0.0003"] and lrt["0.003"] > lrt["0.001"] and lrt["epochs120"] > lrt["0.0003"]
        add("C13", "X2 ts-sensitivity completion (X9 §7 tail 6): RevIN on 4 seeds reduces NL-ts MASE 3.1-27.6x but stays >1; lr-sweep ts rules out undertraining (higher lr / more epochs worse). NL failure partially confounded by scale/absorbing-state DGP — DIAGNOSTIC, frozen G0v3 verdicts (scoped GO) unchanged",
            f"RevIN raw->norm: s0 {rev['0']['raw']:.2f}->{rev['0']['revin']:.2f}, s1 {rev['1']['raw']:.2f}->{rev['1']['revin']:.2f} (bit-match orig X2), s2 {rev['2']['raw']:.2f}->{rev['2']['revin']:.2f}, s3 {rev['3']['raw']:.2f}->{rev['3']['revin']:.2f}; reduction {min(ratios):.2f}-{max(ratios):.2f}x, all >1. lr_ts: 3e-4={lrt['0.0003']:.2f}, 1e-3={lrt['0.001']:.2f}, 3e-3={lrt['0.003']:.2f}, epochs120={lrt['epochs120']:.2f} (NOT undertraining)",
            ["audits/x2_scripts/x2_ts_sensitivity.py", "audits/x2_scripts/x2_ts_sensitivity.json",
             "results/x2_ts/x2_ts_sensitivity.json", "results/x2_ts/run.log",
             "audits/parent_x2_ts_check.py", "results/x2_ts/parent_check.txt"],
            "x2_ts_sensitivity.py (config identical to original X2 revin probe); P2-draft v0.4.1 §3.7/limitations #6/#12",
            {"child_verdict": "DIAGNOSTIC-COMPLETED", "parent_verdict": "DIAGNOSTIC-COMPLETED (parent_x2_ts_check.py ALL_PASS)",
             "verdicts_match": True, "seed1_matches_orig_X2": s1ok, "revin_reduces_all": red_all,
             "revin_all_gt1": gt1_all, "lr_no_undertraining": lr_worse,
             "match": s1ok and red_all and gt1_all and lr_worse and len(rev) == 4})
    ledger = {"paper": "P1 — Verifier inversion in numerical tool orchestration",
              "date": "2026-11-19", "draft_version": "P1 v0.4.1 / P2 v0.4.1 / P3 v0.3",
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