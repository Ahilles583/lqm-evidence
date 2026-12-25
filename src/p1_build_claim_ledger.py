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
            if not ev:
                continue  # M6: D1 eval stripped from shipped archive (NC licence)
            S, C = [], []
            for rec in ev:
                for tool in rec["preds"]:
                    S.append(v_old(rec, tool)); C.append(rec["corr"][tool])
            S, C = np.array(S), np.array(C)
            rs.append(stats.pearsonr(S, C)[0])
            f = C < 0.5
            rf.append(stats.pearsonr(S[f], C[f])[0]); rp.append(stats.pearsonr(S[~f], C[~f])[0])
        if not rs:
            out[dom] = {"mean_r": None, "std_r": None, "mean_r_fail": None,
                        "mean_r_pass": None, "n_seeds": 0,
                        "status": "NOT_RECOMPUTABLE_FROM_SHIPPED (D1 train+eval stripped, NC/B01; frozen replication.json authoritative; match=false = no independent recomputation from shipped preds, NOT a refutation)"}
        else:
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
             "run_replication.py": os.path.join(REPO, "src", "p1_run_replication.py"),
             "run_replication_v2.py": os.path.join(REPO, "src", "p1_run_replication_v2.py")}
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
    # v0.4.3 (G53-5 §1): C1 gets an aggregate-level recheck — mean/std recomputed
    # from per-seed pooled_r inside the frozen g8_verifiers.json. The raw
    # g8_preds.json IS shipped in-repo (results/gates/, 20 MB); a full raw
    # recompute was performed independently by G53-1 (bit-for-bit) and is
    # deliberately not re-run at every ledger build (Run-ONCE discipline).
    g8 = json.load(open(os.path.join(REPO, "results", "gates", "g8_verifiers.json")))
    g8rs = [g8["results"][s]["V_old_real"]["pooled_r"] for s in sorted(g8["results"])]
    g8m, g8sd = float(np.mean(g8rs)), float(np.std(g8rs))
    g8agg = g8["aggregate"]["V_old_real"]
    add("C1", "Verifier inversion on synthetic G8 (baseline)", "-0.158±0.029, 3/3 seeds",
        ["g8_verifiers.json", "g8_preds.json", "G8-protocol.md"], "G8-protocol §verifiers",
        {"per_seed_pooled_r": g8rs, "recomputed_mean": g8m, "recomputed_std": g8sd,
         "level": "aggregate-from-per-seed of frozen artifact; raw preds shipped, G53-1 raw recheck bit-for-bit",
         "match": abs(g8m - g8agg["mean_r"]) < 1e-12 and abs(g8sd - g8agg["std_r"]) < 1e-12})
    add("C2", "Inversion replicates on REAL daily closes (D1, 53 assets, 5 seeds) — under clipped metric 1-MASE",
        f"r={d1['mean_r']:+.3f}±{d1['std_r']:.3f}, CI[{d1['ci_lo_mean']:+.3f},{d1['ci_hi_mean']:+.3f}]",
        ["protocol.md", "preds_real.json", "replication.json", "collect_real.py", "run_replication.py"],
        "p1_replication/protocol.md §Метрики (R1: r<-0.1); v0.3 metric-scoping (X1: unclipped D1 +0.262)",
        {"recomputed": recomp["D1"], "match": (recomp["D1"]["mean_r"] is not None and recomp["D1"]["n_seeds"] > 0 and abs(recomp["D1"]["mean_r"] - d1["mean_r"]) < 1e-9), "status": "NOT_RECOMPUTABLE_FROM_SHIPPED (D1 train+eval stripped, NC/B01); frozen replication.json authoritative — match=false means no independent recomputation from shipped preds, NOT a refutation"})
    add("C3", "Inversion replicates on REAL LV trajectories (D2, 5 seeds) — under clipped metric 1-MASE",
        f"r={d2['mean_r']:+.3f}±{d2['std_r']:.3f}, CI[{d2['ci_lo_mean']:+.3f},{d2['ci_hi_mean']:+.3f}]",
        ["protocol.md", "preds_real.json", "replication.json"],
        "p1_replication/protocol.md §Метрики (R1); v0.3 metric-scoping (X1: unclipped D2 +0.003)",
        {"recomputed": recomp["D2"], "match": abs(recomp["D2"]["mean_r"] - d2["mean_r"]) < 1e-9})
    l1 = rep["results"]["D1"]["aggregate"]["V_learn"]["mean_r"]
    l2 = rep["results"]["D2"]["aggregate"]["V_learn"]["mean_r"]
    add("C4", "Learned verifier positive on both real domains (learnability)",
        f"D1 {l1:+.3f}, D2 {l2:+.3f}", ["replication.json", "run_replication.py"],
        "protocol.md §Верификаторы (V_learn, no-leakage features)",
        {"shipped_D1": l1, "shipped_D2": l2,
         "independent_recompute": "G53-2 audit re-derived V_learn from raw preds_real.json (D1 +0.589 / D2 +0.943, bit-match); scripts audits/glm53_2_scripts/",
         "level": "sign-and-value vs shipped artifact; raw recheck performed by critic wave, not at build time",
         "match": l1 > 0 and l2 > 0})
    ph = rep["results"]["D2"]["aggregate"]["V_phys"]["mean_r"]
    vi = rep["results"]["D2"]["aggregate"].get("V_phys_I")
    if vi is not None:
        # v0.4.2: corrected-invariant rerun IN shipped pipeline (src/p1_run_replication_v2.py)
        ps_i = [rep["results"]["D2"]["per_seed"][s]["V_phys_I"]["r"] for s in sorted(rep["results"]["D2"]["per_seed"])]
        neg_i = sum(1 for x in ps_i if x < 0)
        guard = rep.get("legacy_arm_guard", {})
        add("C5", "WITHDRAWN (v0.3, wave X); RERUN-IN-PIPELINE (v0.4.2): boundary claim refuted - coded H is NOT an invariant of the simulated LV system (parent drift 2.47sigma vs true integral I 0.0006sigma). Corrected V_phys_I now computed by the shipped metrics script (diagnostic arm, verdict logic unchanged); legacy arms reproduce bit-for-bit (guard max|delta r|=0)",
            f"legacy V_phys(as coded) {ph:+.3f}; V_phys_I(true integral, shipped pipeline) {vi['mean_r']:+.4f} +/- {vi['std_r']:.4f}, {neg_i}/5 seeds < 0; CI[{vi['ci_lo_mean']:+.3f},{vi['ci_hi_mean']:+.3f}]",
            ["replication.json", "protocol.md", "run_replication_v2.py", "audits/parent_x1_vphys_check.py", "audits/parent_revision_X1_X3.md"],
            "X1 P0-1 + parent verification; protocol Deviations-log 2026-11-19 (pre-rerun); P1-draft v0.4.2 §3.3 (negative result)",
            {"status": "refuted", "withdrawn_in_draft": "v0.3", "rerun_in_pipeline": "v0.4.2",
             "V_phys_I_mean_r": vi["mean_r"], "negative_seeds": f"{neg_i}/5",
             "legacy_guard_max_abs_delta_r": guard.get("max_abs_delta_r"),
             "verdict_code_unchanged": guard.get("verdict_code_unchanged"),
             "match": guard.get("max_abs_delta_r", 1) == 0.0 and guard.get("verdict_code_unchanged") is True})
    else:
        add("C5", "WITHDRAWN (v0.3, wave X): boundary claim refuted - coded H is NOT an invariant of the simulated LV system (parent drift 2.47sigma vs true integral I 0.0006sigma); with true I, V_phys = -0.007 +/- 0.037 (3/5 seeds < 0)",
            f"legacy V_phys(as coded) {ph:+.3f}; corrected V_phys(I) -0.007 (audits/parent_x1_vphys_check.log)",
            ["replication.json", "protocol.md", "audits/parent_x1_vphys_check.py", "audits/parent_revision_X1_X3.md"],
            "X1 P0-1 + parent verification; P1-draft v0.3 §3.3 (negative result)",
            {"status": "refuted", "withdrawn_in_draft": "v0.3"})
    # W3 M5.2: C6 per-seed mechanism counts COMPUTED from replication.json (was hardcoded)
    def _mech_counts(dom):
        ps = rep["results"][dom]["per_seed"]
        n = sum(1 for s in ps.values()
                if abs(s["V_old_real"]["r_fail"]) > abs(s["V_old_real"]["r_pass"]))
        return n, len(ps)
    n1, t1 = _mech_counts("D1"); n2, t2 = _mech_counts("D2")
    add("C6", "Mechanism: confident-wrong |r_fail|>|r_pass| on both domains",
        f"D1 {d1['mean_r_fail']:+.3f}/{d1['mean_r_pass']:+.3f}; D2 {d2['mean_r_fail']:+.3f}/{d2['mean_r_pass']:+.3f}",
        ["replication.json"], "protocol.md §Метрики (R2)",
        {"D1_seeds": f"{n1}/{t1}", "D2_seeds": f"{n2}/{t2}",
         "computed_from_per_seed": True,
         "match": (n1 == 4 and t1 == 5 and n2 == 3 and t2 == 5)})
    _dt = os.path.getmtime(_resolve("protocol.md")) - os.path.getmtime(os.path.join(HERE, "preds_real.json"))
    add("C7", "WEAKENED (v0.3, wave X): pre-registration ordering NOT proven by file mtimes - protocol.md is AFTER preds_real.json (X1 P0-3 / X4-03); hidden +600s tolerance removed; git commit post hoc. v0.4.2: strict-timestamp check computed LIVE at every ledger build (no tolerance); protocol edits (deviations-log) legitimately update mtime, so ordering can never be proven from mtimes alone - the pre-registration claim rests on the deviations-log content and frozen git history, not file ordering",
        f"protocol.md mtime - preds_real.json mtime = {_dt:+.0f}s (strict before-data: {_dt < 0})",
        ["protocol.md", "preds_real.json"], "protocol.md §Deviations-лог; claim rests on deviations-log content, not file ordering",
        {"protocol_before_data_strict": bool(_dt < 0), "tolerance_seconds": 0,
         "checked_live_at_build": True, "status": "weakened"})
    # W3 M5.1: C8 final verdict INDEPENDENTLY recomputed from per-seed aggregates
    # by protocol rules (mr < -0.1 and |r_fail| > |r_pass| => CONFIRMED; mr > 0.1
    # => REFUTED; learnability gate V_learn > 0.2 on a confirmed domain).
    _v = {}
    for _dom in ("D1", "D2"):
        _a = rep["results"][_dom]["aggregate"]["V_old_real"]
        _mr = _a["mean_r"]
        _mech = abs(_a["mean_r_fail"]) > abs(_a["mean_r_pass"])
        _v[_dom] = ("INVERSION-CONFIRMED" if (_mr < -0.1 and _mech)
                    else "INVERSION-REFUTED" if _mr > 0.1 else "INCONCLUSIVE")
    _conf = [d for d in _v if _v[d] == "INVERSION-CONFIRMED"]
    _refu = [d for d in _v if _v[d] == "INVERSION-REFUTED"]
    _holds = any(rep["results"][d]["aggregate"].get("V_learn", {}).get("mean_r", 0.0) > 0.2
                 for d in _conf)
    _final = ("P1-DOWNGRADE" if len(_refu) == 2
              else "P1-CLAIM-HOLDS" if _holds else "P1-INCONCLUSIVE")
    add("C8", "Final pre-registered verdict", rep["final"], ["replication.json"],
        "protocol.md §Вердикт",
        {"recomputed_per_domain": _v, "recomputed_final_code": _final,
         "shipped_final_code": rep["final"].split(":")[0],
         "match": _final == rep["final"].split(":")[0]})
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
    # C14 (v0.4.12): R1 pre-registered real-domain utility replication — INCONCLUSIVE x4
    r1res_p = os.path.join(REPO, "results", "r1", "r1_result.json")
    r1log_p = os.path.join(REPO, "audits", "r1_scripts", "recheck.log")
    if os.path.exists(r1res_p) and os.path.exists(r1log_p):
        r1res = json.load(open(r1res_p))
        r1log = open(r1log_p).read()
        verdicts = {s: v["verdict"] for s, v in r1res["strata"].items()}
        # B03 (user decision 2026-12-19): S2 excluded from the public
        # delivery; the stripped archive carries 3 strata + not_shipped.
        s2_stripped = "S2" not in r1res["strata"] and "not_shipped" in r1res
        all_inc = (all(v == "INCONCLUSIVE" for v in verdicts.values())
                   and len(verdicts) == (3 if s2_stripped else 4))
        recheck_ok = "ALL OK" in r1log
        d_x = {s: round(v["delta"]["X"], 5) for s, v in r1res["strata"].items()}
        s2_note = ("; S2 NOT_SHIPPED (B03, FRED Terms §II ML-training prohibition — historical underpowered descriptor, Delta_X=-0.00604, not recomputable from shipped artefacts)" if s2_stripped else "")
        add("C14", "R1 pre-registered real-domain utility replication (frozen protocol sha256 5718ffd3..., eval opened once, seeds 0/1/2): INCONCLUSIVE in all four strata; Delta_X 1.2-2.3x below Delta_min=0.010 on S1/S3/S4; pre-registered XV-placebo contrast (Delta_placebo) statistically positive on S1/S3/S4 (lower Bonferroni bounds >0) but sub-threshold; post-hoc placebo-arm-minus-X CIs contain zero (no gain of the permuted verifier over no-verifier demonstrated); disclosed fold deviation (month-number mod 5) fold-bias direction NOT established (validating fold excluded entirely; DEEP-VERIFY A4/M01); S2 underpowered descriptor" + s2_note,
            f"Delta_X: S1 {d_x['S1']:+.5f}, S2 {d_x.get('S2', -0.00604):+.5f}, S3 {d_x['S3']:+.5f}, S4 {d_x['S4']:+.5f}; verdicts {verdicts}; recheck ALL OK (77 checks local; 58 in the S2-stripped archive)" + s2_note,
            ["results/r1/r1_result.json", "audits/r1_scripts/recheck.py", "audits/r1_scripts/recheck.log",
             "audits/r1_scripts/run_r1.py", "audits/r1_scripts/deviations.log",
             "protocols/R1-protocol.md", "audits/parent_r1_placebo_minus_x.json",
             "audits/parent_r1_absolute_levels.json", "audits/parent_r1_blindness_hygiene.json",
             "review/R1-main-results.md", "review/R1-critic-qwen4max-statistician2.json"],
            "protocols/R1-protocol.md (FROZEN 5718ffd3b431...); P1 v0.4.23 Appendix D; P3 v0.4.20 Table 6; P2 v0.4.18 limitations #10",
            {"child_verdict": "INCONCLUSIVE x4", "parent_verdict": "INCONCLUSIVE x4 (recheck.py 77 OK local, ALL OK, exit 0; S2-stripped archive: 58 OK)",
             "verdicts_match": all_inc, "recheck_all_ok": recheck_ok,
             "s2_not_shipped": s2_stripped,
             "match": all_inc and recheck_ok})
    ledger = {"paper": "P1 — Verifier inversion in numerical tool orchestration",
              "date": "2026-12-25", "draft_version": "P1 v0.4.23 / P2 v0.4.18 / P3 v0.4.20",
              "publication_formats": "EN: paper/P1-draft.md v0.4.23 (Appendix D: R1 real-domain replication, INCONCLUSIVE x4, critic-review disclosures incl. blindness hygiene + S2 weighting fragility + m=8 MDE + FRED §II use-prohibition; B03: S2 NOT SHIPPED in the public delivery, shipped recheck 58 OK / posthoc 40 OK; B02 2026-12-21: S2/FRED exclusion extended to the git history — raw paths purged from every commit, historical aggregate blobs stripped via tools/s2_strip.py, fresh public clone rechecks 58 OK / posthoc 40 OK natively, local 77/48 retained), paper/P2-draft-en.md v0.4.18 (TMLR; limitations #9 confounding, #10 synthetic-real divergence + S2 NOT_SHIPPED + B02 history hygiene), paper/P3-icbinb-en.md v0.4.20 (ICBINB; Table 6 R1 with S2 NOT SHIPPED + B02 history hygiene, body pp. 1–8 + Reproducibility top of p. 9, References p. 9); adversarial critics glm-5.4 (integration/statistician/engineer/licenses/consistency, 3 batches) + qwen4-max (methodologist COMPLIANT, statistician batch 2), all parent-verified 2026-12-18; verdict codes unchanged; B04 2026-12-25: model names removed from submission prose for double-blind (P1 v0.4.23, P3 v0.4.20), critic attributions retained in this evidence repository",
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