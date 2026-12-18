# R1 recheck #2 — cross-file consistency after I1 / I2 / F1–F5 fixes

Critic: glm-5.4 (adversarial consistency recheck, second pass). READ-ONLY; this report is the only file written. No eval cache was opened or re-run; all checks are reads of markdown / LaTeX / JSON / shipped audit JSON and arithmetic on `results/r1/r1_result.json`. This file re-exports the full check list of the task (11 items) and supersedes recheck #1 (same path, reviewed at HEAD 56ea472).

Base: HEAD fe230cb (dc62831 = I1/I2/F1–F5 fixes; 56ea472 = finding table; fe230cb = methodologist-critic MINOR fixes). Working tree at review time: uncommitted edits to `MANIFEST`, `audits/r1_scripts/deviations.log`, `review/R1-main-results.md`, untracked `review/R1-critic-glm54-engineer2.json`.

## Verdict: REVISE (1 MAJOR, 5 MINOR; no BLOCKER)

The I1 correction is consistent across all current text sources: P1, P2 (markdown), P3, the four R1 review fragments, ledger C14 claim text, deviations log. Every R1 number in the articles matches the shipped JSON and the audit JSONs. CI captions, FRED no-redistribution and the Binance carve-out are consistent wherever they are stated. The one MAJOR is a stale shipped artefact, not a text defect: `paper/latex/p2/main.pdf` was not rebuilt after the I1 fix and still carries the withdrawn claim, the old audit name as an active reference and version v0.4.10.

---

## Verified consistent

1. **Versions.** `paper/P1-draft.md:3` header and `:371` Status = v0.4.14; `paper/P2-draft-en.md:3` and `:288` = v0.4.11; `paper/P3-icbinb-en.md:5` = v0.4.12. History notes describe I1 (rename + WITHDRAWN) and I2 (single seed-pooled CI) correctly; P1/P3 LaTeX banners carry the same notes.
2. **I1 formulation across files.** Same substance in `P1:214, 371, 388`; `P2:3, 259`; `P3:5, 161`; `review/R1-p1-appD-en.md:16`; `review/R1-p3-insert-en.md:1`; `review/R1-replication-section-en.md:14`; `review/R1-main-results.md:27, 75, 106`; C14 claim in `src/p1_build_claim_ledger.py:252`; deviations-log row `critic-finding-I1-blocker`. Statement: pre-registered Δ_placebo statistically positive on S1/S3/S4 (lower Bonferroni bounds > 0) but 1.2–2.3× below Δ_min; post-hoc placebo−X contrast contains zero on every stratum (permuted verifier adds nothing over no-verifier). No contradiction between these files.
3. **Forbidden phrases.** "indistinguishable from placebo" survives only as an explicit negation (`not "indistinguishable from placebo"`) in P1:388, AppD:16, P3:161, p3-insert:1 and the P3/P1 PDFs; "no detected specificity over placebo" only in I1/WITHDRAWN/history context (P1:371, P3:5, R1-main-results:75/106, deviations log, integration-critic report); "placebo reproduces almost the entire gain" only inside the integration-critic report. No active use in any EN body.
4. **Old audit name.** `parent_r1_xv_placebo_contrast` has no active citation in any paper, review fragment, ledger or release card. Residual mentions: deviations.log:45/54 (history rows), the integration-critic report, `MANIFEST:123` (the stale file is still tracked — see m4), and the stale P2 PDF (M1).
5. **FRED no-redistribution.** Same statement in `DATA-SOURCES.md:97, 131, 141`, `release/hf-evidence-card.md:81–84`, `release/nc-deposit/README.md:34, 46, 64–66, 76`, `release/nc-deposit/LICENSE-FRED`, `.zenodo.json` notes, P1 Appendix D, P3:161 and the P3 PDF (p. 8, Reproducibility paragraph). No file uses "FRED public domain" as a redistribution licence claim; per-series public-domain status is mentioned only to explain that FRED Terms §II governs.
6. **Binance carve-out (5 groups).** Identical enumeration (`data/r1/cache_*_seed*_d.npz`, `data/r1/registry.json`, `results/r1/r1_choices_*.json`, `results/r1/q1_inventory.json`, `results/r1/r1_result.json` → CC BY-NC-SA 4.0) in `DATA-SOURCES.md:113–120`, `release/hf-evidence-card.md:89–95`, `.zenodo.json` notes, `planning/LICENSE-audit.md:153`. `release/nc-deposit/README.md:62` says "five Binance-derived groups" and defers to DATA-SOURCES §6. No "CC BY 4.0" claim for these five groups in any file.
7. **CI captions.** R1 caption is "single seed-pooled cluster-bootstrap interval — seeds pooled within cluster, not resampled, conditional on seeds 0/1/2 — not a mean of per-seed endpoint pairs" at P1:379, P3:152, replication:5, AppD:7. P3:85 (λ/oracle) is untouched and still correctly reads "means of per-seed 95% bootstrap endpoint pairs" (different experiment, correct).
8. **Numbers vs shipped JSON.**
   - Main table (P1:383–386, AppD table, replication table, P3 Table 6 at 4 d.p.) vs `results/r1/r1_result.json`: Δ/L/U for X and placebo, m, n_clusters, verdict — all match for S1–S4.
   - P1:388 Δ_placebo +0.00463 [+0.00228, +0.00693], +0.00830 [+0.00548, +0.01165], +0.00710 [+0.00354, +0.01084] — match.
   - Ratios Δ_min/Δ_X = 2.29 / 1.19 / 1.44; Δ_min/Δ_placebo = 2.16 / 1.20 / 1.41 (S1/S3/S4) → "1.2–2.3×" correct.
   - Post-hoc contrast S1 −0.00026 [−0.00078, +0.00027], S2 −0.00227 [−0.01202, +0.00564], S3 +0.00010 [−0.00038, +0.00057], S4 −0.00014 [−0.00099, +0.00071] — match `audits/parent_r1_placebo_minus_x.json` `seed_mean`; and d_X − d_placebo from `r1_result.json` equals the audit delta on all four strata.
   - Choice-overlap shares (P1:388, P3:161) and absolute levels (XV − best_fixed = −0.00838 / −0.00821 / +0.00472 / +0.01853; S1/S2 below best fixed, S3/S4 above) — match the two audit JSONs.
   - Pooled descriptive X +0.00342, placebo +0.00406 — match.
   - Synthetic A: Δ_X +0.01495 [+0.00998, +0.02021], Δ_placebo +0.01739 [+0.01213, +0.02301], B Δ_X +0.00038 [−0.00468, +0.00553] — match `audits/arch_close_scripts/ab_run/a_result.json`.
9. **Referenced audits exist.** `audits/parent_r1_placebo_minus_x.{py,json}`, `audits/parent_r1_absolute_levels.{py,json}`, `audits/parent_r1_blindness_hygiene.{py,json}`, `audits/parent_r1_posthoc_check.py`, `audits/r1_scripts/{run_r1,recheck}.py`, `deviations.log`, `recheck.log`, `review/R1-main-results.md` — all present and listed in MANIFEST.
10. **PDF hygiene (fitz scan, full text).** P1 PDF = 29 pages (References begin p. 28). P3 PDF = 9 pages; body (Lessons + Ethics + Reproducibility) ends on p. 9 top, References start on p. 9. CJK = 0 and Cyrillic = 0 in both PDFs. P3 PDF contains `placebo−X`, `parent_r1_placebo_minus_x`, the FRED no-redistribution sentence, and the I1 correction note. P1 PDF contains the corrected Appendix D text (verified: +0.00437, +0.00228, +0.00463, 1.2–2.3×, placebo-arm-minus-X, seed-pooled). P2 PDF: see M1.

---

## Findings

### M1 — MAJOR — P2 PDF is stale and still carries the withdrawn I1 wording

- **Where:** `paper/latex/p2/main.pdf` (mtime 11:33) vs `paper/latex/p2/main.tex` / `p2_body.tex` (mtime 12:26).
- **Quote (PDF p. 12, Limitations item 10):** "with no detected specificity of the learned verifier over a permuted-verifier placebo at the achieved resolution (post-hoc paired XV−placebo CIs contain zero; results/r1/r1_result.json, audits/parent_r1_xv_placebo_contrast.json; …)". The same PDF's version note reads "(v0.4.10)".
- **Why defect:** the markdown source (`paper/P2-draft-en.md:259`) and the tex (v0.4.11) already carry the corrected text, but the shipped PDF was not rebuilt. The P2 PDF — a deliverable — states the withdrawn claim, cites the withdrawn audit name as an active reference, and reports the wrong version. This is the I1 BLOCKER surviving in one artefact.
- **Fix:** rebuild `paper/latex/p2/main.pdf` from the current tex (`python paper/latex/build_latex.py p2 && tectonic main.tex`), then re-verify: PDF text must contain "placebo-arm-minus-X", "parent_r1_placebo_minus_x", "v0.4.11", and must not contain "xv_placebo_contrast" or "no detected specificity".

### m1 — MINOR — residual pre-I1 sentence contradicts line 27 of the same report

- **Where:** `review/R1-main-results.md:21`.
- **Quote:** "Placebo-контроль даёт почти тот же прирост (0.00463): отличие выученного V от перемешанного V не обнаружено при данной мощности (см. контраст ниже), эквивалентность не доказана."
- **Why defect:** line 27 and the finding table (line 106) of the same report state that the XV−placebo contrast is statistically positive on S1/S3/S4 (L = +0.00228 > 0 on S1). "Не обнаружено" is the withdrawn reading; "см. контраст ниже" now points at the placebo−X contrast, which measures a different quantity. Internal contradiction in the report the articles cite as the full R1 record.
- **Fix:** replace with "прирост над placebo-контролем статистически положителен (Δ_placebo = 0.00463, L = +0.00228 > 0), но в ~2.2 раза ниже Δ_min".

### m2 — MINOR — claim ledger still records the pre-I1 paper versions

- **Where:** `src/p1_build_claim_ledger.py:259 (protocol_ref), 264 (draft_version), 265 (publication_formats)` → `results/p1/claim_ledger.json`.
- **Quote:** `draft_version` = "P1 v0.4.13 / P2 v0.4.10 / P3 v0.4.11"; `protocol_ref` = "P1 v0.4.13 Appendix D; P3 v0.4.11 Table 6; P2 v0.4.10 limitations #10".
- **Why defect:** the ledger is the claim-to-source index; it points at versions that predate the I1/I2 corrections.
- **Fix:** bump to P1 v0.4.14 / P2 v0.4.11 / P3 v0.4.12 in the builder and rebuild (`make p1_ledger`).

### m3 — MINOR — MANIFEST does not verify on the working tree

- **Where:** `MANIFEST` (in-flight, uncommitted).
- **Quote:** `shasum -a 256 -c MANIFEST` → 5198 OK, 0 FAILED on the current working tree at review time (HEAD fe230cb + in-flight edits).
- **Why defect:** nothing at review time, but the tree is mid-edit (`MANIFEST`, `deviations.log`, `R1-main-results.md` uncommitted): any further edit to a tracked file after the last manifest build breaks the gate. Keep the gate green by re-running `make p1_manifest && make verify_manifest` after m1/m2/m4 land.
- **Fix:** after the remaining fixes, rebuild MANIFEST and re-verify (expect all OK).

### m4 — MINOR — stale audit file still tracked and shipped

- **Where:** `audits/parent_r1_xv_placebo_contrast.json` (tracked in git, `MANIFEST:123`, present in `release/p2-supplementary.zip` and `p3-supplementary.zip`).
- **Why defect:** it is the pre-rename twin of `parent_r1_placebo_minus_x.json` without the `contrast_definition` field; it carries the mislabel without the correction. No current paper cites it, but it ships under the old, wrong name.
- **Fix:** delete it (and rebuild MANIFEST/zips), or keep it as a historical artefact with a one-line `superseded_by` note.

### m5 — MINOR — post-hoc CI construction under-described in the audit JSON

- **Where:** `audits/parent_r1_placebo_minus_x.json`, field `ci`.
- **Quote:** "two-sided 95% percentile, cluster bootstrap (equal cluster weight)".
- **Why defect:** P1:388 and AppD:16 describe this interval as "seed-mean of per-seed endpoint pairs", which is what the script does; the JSON field does not say so — the same kind of gap that produced I2.
- **Fix:** extend the `ci` string to "… per seed, then endpoints averaged over seeds 0/1/2 (seed effect not resampled)" and regenerate via `make r1_posthoc_check`.

---

## Not a defect (checked, no action)

- P1 PDF has no "v0.4.14" string: the build strips the version banner and Status footer by design; the version lives in the markdown source only.
- `data/r1/provenance.json` labels the four FRED series "per-series (audit before release)": fetch-time record; the decision is in `LICENSE-FRED` and `planning/LICENSE-audit.md` §7.4.
- `.zenodo.json` top-level `license: cc-by-4.0` is kept while the notes carry the per-file carve-out; Zenodo has no per-file field and the notes are explicit.
- ICBINB page limit: P3 body text closes on p. 9 (Ethics/Reproducibility tail, before References) — the constraint "refs on page 9" holds; References start on p. 9. "≤ 8 pages body without references" is met only under the reading that Ethics/Reproducibility statements are not counted as body, comparable to the accepted ICBINB convention. If the venue counts them as body, the paper is 9 pages of body and over the limit — flagging as a note, not a finding, since the venue's rule is not in the repo.
