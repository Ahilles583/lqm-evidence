#!/usr/bin/env python3
"""P1 v0.4.2: corrected-invariant V_phys rerun IN the shipped pipeline (X9 §7 leftover).

Deviation (pre-registered in protocol Deviations-log BEFORE metrics):
  X1 P0-1 refuted the boundary claim: coded H = b*x - ln x + a*y - ln y is NOT an
  invariant of x' = a*x - b*x*y ; y' = -c*y + d*x*y (c=0.8, d=0.4). True integral:
  I = d*x - c*ln(x) + b*y - a*ln(y). This rerun adds arm V_phys_I alongside the
  legacy V_phys (kept for history). Same normalization recipe: std on TRUE support
  trajectory + 1e-6. Diagnostic arm: does NOT enter verdict logic (boundary claim
  stays WITHDRAWN regardless of sign).
Run ONCE per reproduce; deterministic given preds_real.json.
"""
import json, os, time
import numpy as np
from scipy import stats
import p1_run_replication as base

REPO = base.REPO
OUT = base.OUT
C_LV, D_LV = 0.8, 0.4  # generator constants (p1_collect_real.make_d2_task)


def v_phys_i(rec, tool):
    """D2 only: drift of TRUE integral I along (prey_pred_raw, pred_true)."""
    m = rec["meta"]; a, b = m["a"], m["b"]
    pred_std = np.array(rec["preds"][tool])
    prey_pred = np.maximum(pred_std * rec["ys"] + rec["ym"], 1e-6)
    K = len(base.arr(rec, "sy"))
    pred_true = np.maximum(np.array(m["pred_true"])[K:], 1e-6)
    I = D_LV * prey_pred - C_LV * np.log(prey_pred) + b * pred_true - a * np.log(pred_true)
    prey_s = np.maximum(np.array(m["prey_true"])[:K], 1e-6)
    pred_s = np.maximum(np.array(m["pred_true"])[:K], 1e-6)
    I_s = D_LV * prey_s - C_LV * np.log(prey_s) + b * pred_s - a * np.log(pred_s)
    scale = float(np.std(I_s)) + 1e-6
    return float(-np.mean(np.abs(I - I_s.mean())) / scale)


def main():
    t0 = time.time()
    # --- guard: legacy V_phys must reproduce shipped values bit-for-bit ---
    shipped = json.load(open(os.path.join(OUT, "replication.json")))
    data = json.load(open(os.path.join(OUT, "preds_real.json")))
    ev0 = [r for r in data["seeds"]["seed0"]["eval"] if r["domain"] == "D2"]
    # recompute legacy per-seed r on seed0 rows to prove no config drift
    sp0, corr0, tid0 = [], [], []
    for ti, rec in enumerate(ev0):
        for tool in sorted(rec["preds"]):
            sp0.append(base.v_phys(rec, tool))
            corr0.append(rec["corr"][tool]); tid0.append(ti)
    st0 = base.corr_stats(np.array(sp0), np.array(corr0), np.array(tid0), "V_phys")
    ref0 = shipped["results"]["D2"]["per_seed"]["seed0"]["V_phys"]
    drift = abs(st0["r"] - ref0["r"])
    assert drift == 0.0, f"config drift: legacy seed0 r {st0['r']} vs shipped {ref0['r']}"
    print(f"[guard] legacy V_phys seed0 r={st0['r']:+.6f} == shipped (|delta|={drift:.1e})", flush=True)

    # --- full rerun: all arms incl. V_phys_I ---
    results = {}
    for domain in ["D1", "D2"]:
        per_seed = {}
        for skey, sdata in data["seeds"].items():
            tr = [r for r in sdata["train"] if r["domain"] == domain]
            ev = [r for r in sdata["eval"] if r["domain"] == domain]
            if not ev:
                continue
            Xtr, sr_tr, sb_tr, so_tr, sp_tr, Ctr, tt_tr, ti_tr, tools = base.build_rows(tr, domain)
            Xev, sr_ev, sb_ev, so_ev, sp_ev, Cev, tt_ev, ti_ev, _ = base.build_rows(ev, domain)
            seed_i = int(skey[-1])
            learned = base.train_learned(Xtr, Ctr, Xev, seed=seed_i)
            arms = {"V_old_real": so_ev, "V_ref": sr_ev, "V_boot": sb_ev, "V_learn": learned}
            if domain == "D2":
                arms["V_phys"] = sp_ev
                spi = np.array([v_phys_i(rec, tool) for rec in ev for tool in tools])
                arms["V_phys_I"] = spi
            rep = {}
            for name, sc in arms.items():
                st = base.corr_stats(sc, Cev, ti_ev, name)
                st["per_tool"] = base.per_tool(sc, Cev, tt_ev, tools)
                rep[name] = st
            per_seed[skey] = rep
            line = " ".join(f"{k}:r={v['r']:+.3f}" for k, v in rep.items())
            print(f"[{time.time()-t0:.0f}s] {domain} {skey} {line}", flush=True)
        if not per_seed:
            # M6: D1 eval stripped from shipped archive (NC licence).
            # Use frozen shipped results for this domain.
            results[domain] = shipped["results"][domain]
            results[domain]["_note"] = "NOT_SHIPPED_NC: D1 eval stripped; frozen shipped values authoritative"
            print(f"{domain}: eval not shipped (NC); using frozen shipped results", flush=True)
            continue
        agg = {}
        for name in per_seed[next(iter(per_seed))]:
            rs = [per_seed[s][name]["r"] for s in per_seed]
            cis = [per_seed[s][name]["ci95_task_bootstrap"] for s in per_seed]
            rf = [per_seed[s][name]["r_fail"] for s in per_seed]
            rp = [per_seed[s][name]["r_pass"] for s in per_seed]
            agg[name] = {"mean_r": float(np.mean(rs)), "std_r": float(np.std(rs)),
                         "mean_r_fail": float(np.mean(rf)), "mean_r_pass": float(np.mean(rp)),
                         "ci_lo_mean": float(np.mean([c[0] for c in cis])),
                         "ci_hi_mean": float(np.mean([c[1] for c in cis]))}
        results[domain] = {"per_seed": per_seed, "aggregate": agg}

    # --- verdict logic UNCHANGED from frozen protocol (V_phys_I not in verdict) ---
    verdict = {}
    for domain in ["D1", "D2"]:
        if domain not in results:
            continue
        agg = results[domain]["aggregate"]
        old = agg["V_old_real"]; mr = old["mean_r"]
        mech = abs(old["mean_r_fail"]) > abs(old["mean_r_pass"])
        if mr < -0.1 and mech:
            v = "INVERSION-CONFIRMED"
        elif mr > 0.1:
            v = "INVERSION-REFUTED"
        else:
            v = "INCONCLUSIVE"
        entry = {"verdict": v, "V_old_real_mean_r": mr, "mechanism_fail_gt_pass": mech}
        if domain == "D2" and "V_phys" in agg:
            ph = agg["V_phys"]["mean_r"]
            entry["V_phys_mean_r"] = ph
            entry["boundary_claim"] = False  # v0.4.3 (G53-2 §3.4): dead legacy True neutralized; claim WITHDRAWN (X1 P0-1)
            entry["boundary_claim_legacy_raw"] = bool(ph > 0 and mr < 0)  # historical coded-H computation, NOT a live claim
            entry["V_phys_I_mean_r"] = agg["V_phys_I"]["mean_r"]
            entry["boundary_claim_status"] = "WITHDRAWN (X1 P0-1); V_phys_I is a diagnostic arm"
        entry["V_learn_mean_r"] = agg.get("V_learn", {}).get("mean_r", 0.0)
        verdict[domain] = entry
    conf = [d for d in verdict if verdict[d]["verdict"] == "INVERSION-CONFIRMED"]
    refu = [d for d in verdict if verdict[d]["verdict"] == "INVERSION-REFUTED"]
    p1_holds = any(verdict[d].get("V_learn_mean_r", 0) > 0.2
                   for d in conf)  # v0.4.3: boundary term removed — claim WITHDRAWN (X1 P0-1), field is dead False
    if len(refu) == 2:
        final = "P1-DOWNGRADE: inversion refuted on both real domains (synthetic-only scoped note)"
    elif p1_holds:
        final = "P1-CLAIM-HOLDS: inversion confirmed on >=1 real domain with learnability (boundary claim withdrawn)"
    else:
        final = "P1-INCONCLUSIVE: see per-domain verdicts"

    # --- guard 2: legacy arms must match shipped values (bit-for-bit) ---
    max_delta = 0.0
    for dom in results:
        for skey in results[dom]["per_seed"]:
            for name, st in results[dom]["per_seed"][skey].items():
                if name == "V_phys_I":
                    continue
                old_r = shipped["results"][dom]["per_seed"][skey][name]["r"]
                max_delta = max(max_delta, abs(st["r"] - old_r))
    assert max_delta == 0.0, f"legacy arms drifted: max|delta r|={max_delta:.3e}"
    assert final.split(":")[0] == shipped["final"].split(":")[0], \
        f"verdict-code drift: {final.split(':')[0]} vs {shipped['final'].split(':')[0]}"
    # v0.4.3: full-string equality replaced by verdict-CODE equality — the wording
    # changed intentionally ("learnability/boundary" -> "learnability (boundary claim
    # withdrawn)") after the boundary claim was withdrawn; the code P1-CLAIM-HOLDS
    # must still be identical (G53-2 §3.4).
    print(f"[guard] legacy arms max|delta r|={max_delta:.1e}; verdict code unchanged ({final.split(':')[0]})", flush=True)

    out = {"config": {"n_boot": base.N_BOOT, "boot_seed": base.BOOT_SEED, "fail_thr": base.FAIL_THR,
                      "v_phys_I": {"integral": "I = d*x - c*ln(x) + b*y - a*ln(y)",
                                   "c": C_LV, "d": D_LV,
                                   "normalization": "std(I on true support)+1e-6",
                                   "role": "diagnostic arm; boundary claim stays WITHDRAWN"}},
           "results": results, "verdict": verdict, "final": final,
           "legacy_arm_guard": {"max_abs_delta_r": max_delta,
                                "verdict_code_unchanged": True,
                                "shipped_final_wording": shipped["final"],
                                "note": "v0.4.3: wording updated (boundary withdrawn); guard checks verdict CODE equality"}}
    with open(os.path.join(OUT, "replication.json"), "w") as f:
        json.dump(out, f, indent=1)
    vi = results["D2"]["aggregate"]["V_phys_I"]
    per_seed_i = [results["D2"]["per_seed"][s]["V_phys_I"]["r"] for s in sorted(results["D2"]["per_seed"])]
    print(f"V_phys_I mean_r={vi['mean_r']:+.4f} +/- {vi['std_r']:.4f}; per-seed {[round(x,4) for x in per_seed_i]}", flush=True)
    print(f"negative seeds: {sum(1 for x in per_seed_i if x < 0)}/5", flush=True)
    print(final, flush=True)
    print(f"Saved replication.json; total {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
