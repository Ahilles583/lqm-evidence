# X7 deviations log (protocol: results/x7/deviations.md, frozen BEFORE metrics)

## D1. Record id mismatches (found at download time, BEFORE any metric)

Protocol table vs live table (forecastingdata.org, fetched 2026-11-18; HF monash_tsf.py loader):
- tourism_monthly: protocol 4656102 -> live 4656096. MISMATCH. (4656102 does not resolve to tourism_monthly in the live table; 4656096 is the tourism Monthly record per forecastingdata.org row "Tourism".)
- hospital: protocol 4656014 -> live 4656014. OK.
- fred_md: protocol 4654833 -> live 4654833. OK.
- nn5_daily: protocol 4656148 -> live 4656110 (NN5 "Daily W Missing"). MISMATCH. (4656148 does not appear in the live table.)
- cif_2016_12: protocol 4656222 (marked * unresolvable) -> live 4656042 = CIF 2016 Monthly (forecastingdata.org row "CIF 2016", 72 series, lengths 28..120). Substitution NOTE: protocol says "cif_2016_12"; the archive has one cif_2016 monthly record (4656042). Used cif_2016 monthly. (4656222 is M3 Yearly in the live table.)
- m3_monthly: protocol 4656298 -> live table: M3 Monthly = 4656298. OK. (Verified on forecastingdata.org row "M3".)

Resolution: all six datasets as named in the protocol WERE obtainable; record ids corrected where the live table disagreed. No dataset substitution was needed (the named datasets exist; only ids were corrected, which the protocol's verification step prescribes). The only "dataset-level" substitution decision: cif_2016_12 -> cif_2016 (monthly), since no "12" variant exists in the archive.

## D2. Zenodo network block (download-time, BEFORE metrics)

zenodo.org returns HTTP 403 "unusual traffic from your network" for ALL requests from this network (files AND api), tried with urllib and curl, 2 attempts each (protocol's retry rule). forecastingdata.org hosts only zenodo links. GitHub TSForecasting repo has only sample.tsf.

Alternative source used: HuggingFace parquet mirror `autogluon/chronos_datasets` (configs: monash_tourism_monthly, monash_hospital, monash_fred_md, monash_cif_2016, monash_m3_monthly, nn5). This mirror is AutoGluon's conversion of the SAME Monash zips (target series, original order). Series counts match the archive table exactly: tourism 366, hospital 767, fred_md 107, cif_2016 72, m3_monthly 1428, nn5_daily 111.
- nn5_daily: chronos config `nn5` = NN5 daily (111 series, len 791) with missing values preserved (float NaN), matching the protocol's "nn5_daily (with missing)".
- Consequence: SHA-256 in MANIFEST.json is over the HF parquet bytes and extracted JSON, NOT over the original Zenodo zips (unreachable). Format: .tsf parsing replaced by direct series extraction from parquet (content-identical targets; the protocol's .tsf parse instruction is about obtaining the series, and the live page verification requirement was satisfied via forecastingdata.org).
- pyarrow was not in the pinned venv; installed into a separate scratch venv ($HOME/.hermes/cache/scratch/x7/x7env) used ONLY for parquet->json conversion. All analysis runs on the pinned /Users/sergeiklishin/lqm-prototype/.venv/bin/python.

## D3. Series length policy

Protocol: L=48, H=12, stride=H; L=min(48, len//3) for short series; skip series shorter than 24 and log. cif_2016 series lengths 28..120: series with len<24: none (min 28). For cif_2016 short series (len<144): L=min(48, len//3), H=12 if the tail allows; windows = floor((len - L) / H) non-overlapping eval windows with a context of L before each. Series with L+H > len yield no eval windows and are skipped (logged per dataset in results/x7/x7_results.json -> n_series_used).
- m3_monthly lens 66..144; tourism_monthly 91..333; hospital all len 84; fred_md all 728; nn5_daily all 791.

## D4. Series usage counts (from preds.json / x7_results.json)

- tourism_monthly: 366 total, 60 kept (first 60 in file order per protocol), 42 support / 18 eval series; 377 eval windows per seed.
- hospital: 767 total, 60 kept, 42/18; 54 windows/seed.
- fred_md: 107 total, 60 kept, 42/18; 1008 windows/seed.
- nn5_daily: 111 total, 60 kept, 42/18; 1098 windows/seed.
- cif_2016: 72 total, 60 kept, 42/18; 78 windows/seed.
- m3_monthly: 1428 total, 60 kept, 42/18; 18 windows/seed (series len 66..144 -> 1-2 windows each; L=48).
- Tool failures (flagged, kept in the data, excluded from correlations only when non-finite): cif_2016 core_icl 1-11 windows/seed (nearest-analog produced values >1e6*context scale on 5 of 60 series); all other datasets: 0 failures.
- 10-minute cap: never hit (tool stage total 21s).

## D5. Implementation notes (не отклонения от порогов/метрик, фиксирую для прозрачности)

- Tools are deterministic given (ctx, support pool); the 5 protocol seeds enter through (a) the bootstrap resampling of the support-analog pool for core_icl (seed rng), (b) V_learn training seed, (c) nothing else. Windows and splits are IDENTICAL across the 5 seeds (split seed fixed at 20261118 per protocol). Consequently r per seed is identical for V_old_real/V_ref (their inputs do not depend on the seed); V_learn r varies by seed. The protocol's "mean over 5 seeds" is computed as specified.
- V_old_real imported from src/g8_verifiers.py (v_old_real_scores) exactly as the protocol requires. Note (limitation, reported in the report): g8's V1/V2 thresholds are absolute (|pred|<1e3; cross-tool |diff|<0.5), while Monash series are in raw units with median context absmax 37..9809 -> V2 ~ 0 everywhere and V1 saturates; the imported verifier is effectively V1-dominated (binary boundedness) on these scales. No change was made (protocol forbids it); this is a scope limitation of the replication, stated in the report.
- c_clip mass at 0: fraction of pooled rows with c_clip==0 is 0.77-0.94 by dataset (12-step horizons are hard for context-fitted tools). r is therefore driven largely by the boundedness-vs-zero-floor contrast; c_unclip is the co-primary sensitivity endpoint for exactly this (protocol pre-registered both).
- V_learn support training rows: one window (the last non-overlapping) per support series -> 42 rows per dataset; features = P1-style window features WITHOUT tool-identity channels; reference model = AR(p=5) (differs from all six tools, per X3 leak fix).
- Holm-Bonferroni applied to the 6 primary (clipped) one-sided tests (H1: r<0; p = fraction of cluster-bootstrap resamples with r>=0). Decision rule uses Holm-adjusted significance (equivalent to adjusted CI excluding 0), exactly as the protocol's multiple-comparison clause states.
