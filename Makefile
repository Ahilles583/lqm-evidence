PY ?= python3
SRC := src
RES := results

.PHONY: reproduce p1_collect p1_metrics p1_ledger p1_figures p1_manifest verify_manifest p2_check p2a_check x2ts_check p3_routing p3_diag p3_cov r1_posthoc_check r1_recheck verify

reproduce: p1_metrics p1_ledger p1_figures p2_check p2a_check x2ts_check p3_routing p3_diag p3_cov r1_posthoc_check verify
	@echo "=== reproduce complete ==="

# R1 post-hoc descriptive audits recheck (frozen choices + shipped d.npz only;
# no raw caches, no new eval opening). Full R1 verdict recheck needs eval preds
# caches (NC deposit): audits/r1_scripts/recheck.py, 77 OK local / 58 OK in
# the S2-stripped archive (B03: S2 excluded from public delivery).
r1_posthoc_check:
	$(PY) audits/parent_r1_posthoc_check.py

# Full R1 verdict recheck (77 checks local; 58 in the S2-stripped archive —
# B03: S2 excluded from public delivery) from frozen choices + eval preds caches.
# Requires local eval caches (data/r1/, regenerable from local NC raw data (not shipped; see DATA-SOURCES.md §6));
# not part of `reproduce` because the caches are not in the anonymous archive.
# Methodologist critic F4 (deleg_680007f4): explicit target for release audit.
r1_recheck:
	$(PY) audits/r1_scripts/recheck.py

# Full re-collection from raw candles (needs SCREENER_DATA); optional, preds shipped.
p1_collect:
	$(PY) $(SRC)/p1_collect_real.py

p1_metrics:
	$(PY) $(SRC)/p1_run_replication_v2.py

p1_ledger:
	$(PY) $(SRC)/p1_build_claim_ledger.py

p1_figures:
	$(PY) paper/make_figures_v2.py
	$(PY) paper/make_figures_x_v2.py
	$(PY) paper/make_figures_p2.py
	$(PY) paper/make_figures_p3.py
	$(PY) paper/figures_to_pdf.py

p1_manifest:
	$(PY) $(SRC)/p1_build_manifest.py

# Verify every MANIFEST hash against the working tree (macOS shasum; G53-5/G53-6 request).
verify_manifest:
	@shasum -a 256 -c MANIFEST | grep -v ': OK$$' ; test $$(shasum -a 256 -c MANIFEST | grep -c ': OK$$') -eq $$(wc -l < MANIFEST) && echo "MANIFEST: all OK"

p2_check:
	$(PY) $(SRC)/p2_run_check.py

# P2-A parent recheck from shipped per-row preds (deterministic, no MPS training).
p2a_check:
	$(PY) audits/parent_p2a_check.py

# X2 ts-sensitivity parent recheck from shipped JSON (deterministic, no training).
x2ts_check:
	$(PY) audits/parent_x2_ts_check.py

p3_routing:
	$(PY) $(SRC)/p3_run_p3.py

p3_diag:
	$(PY) $(SRC)/p3_diagnostic_within_task.py

p3_cov:
	$(PY) $(SRC)/p3_parent_cov_decomposition.py

verify:
	$(PY) -c "import json,sys; l=json.load(open('$(RES)/p1/claim_ledger.json')); \
	assert l['all_artifacts_present'], 'missing artifacts'; \
	failed=[]; weakened=[]; unchecked=[]; \
	[failed.append(c['id']) if (c['independent_recheck'] is not None and c['independent_recheck'].get('match') is False and not str(c['independent_recheck'].get('status','')).startswith('NOT_RECOMPUTABLE')) else (weakened.append(c['id']) if (c['independent_recheck'] is not None and (c['independent_recheck'].get('status')=='weakened' or str(c['independent_recheck'].get('status','')).startswith('NOT_RECOMPUTABLE'))) else (unchecked.append(c['id']) if (c['independent_recheck'] is not None and 'match' not in c['independent_recheck'] and c['independent_recheck'].get('status') not in ('weakened',)) else None)) for c in l['claims']]; \
	print('recheck FAILED:',failed) if failed else None; \
	print('recheck WEAKENED (disclosed limitations, not passes):',weakened) if weakened else None; \
	print('recheck UNCHECKED (no match field):',unchecked) if unchecked else None; \
	sys.exit(1 if failed or unchecked else 0)"