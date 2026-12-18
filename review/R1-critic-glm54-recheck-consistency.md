# R1 recheck — cross-file consistency after I1 / I2 / F1–F5 fixes

Critic: glm-5.4 (adversarial consistency recheck). READ-ONLY; this report is the only file written. No eval cache, `data/` or `results/` artefact was opened or re-run; all checks are reads of markdown/LaTeX/JSON/PDF and arithmetic on the shipped JSON.

Base: HEAD 56ea472 (dc62831 = the I1/I2/F1–F5 fix commit; 56ea472 adds the finding table to `review/R1-main-results.md`). Working tree at review time also had uncommitted edits to `Makefile`, `audits/r1_scripts/deviations.log`, `src/p1_build_manifest.py` (mode only) and an untracked `review/R1-critic-qwen4max-methodologist.json`.

## Verdict: REVISE (2 MAJOR, 5 MINOR; no BLOCKER)

The I1 correction itself is consistent everywhere: the formulation, the numbers and the audit references agree in P1, P2 (markdown), P3, the four R1 review fragments, claim ledger C14 and the deviations log, and every R1 number in the articles matches the shipped JSON. What remains is one stale shipped PDF that still carries the withdrawn I1 wording, one internal contradiction inside the R1 report, and a set of release/ledger references that were not bumped with the papers.

---

## Verified consistent

1. **Versions (markdown headers).** `paper/P1-draft.md:3` = v0.4.14; `paper/P2-draft-en.md:3` and `:288` = v0.4.11; `paper/P3-icbinb-en.md:5` = v0.4.12. History notes describe I1 (rename + WITHDRAWN) and I2 (single seed-pooled CI) correctly. P1 and P3 LaTeX banners carry the same notes.
2. **I1 formulation across files.** Same substance in P1:214, P1:371, P1:388; P2:3, P2:259; P3:5, P3:161; `review/R1-p1-appD-en.md:16`; `review/R1-p3-insert-en.md:1`; `review/R1-replication-section-en.md:14`; `review/R1-main-results.md:27,75,106`; C14 claim text in `src/p1_build_claim_ledger.py:252`; deviations log row `critic-finding-I1-blocker`. Statement everywhere: pre-registered Δ_placebo is statistically positive on S1/S3/S4 (lower Bonferroni bounds > 0) but 1.2–2.3× below Δ_min; the post-hoc placebo−X contrast contains zero on every stratum (permuted verifier adds nothing over no-verifier). No contradictions between files.
3. **Forbidden phrases.** Repo-wide grep: "indistinguishable from placebo" survives only as the explicit negation `not "indistinguishable from placebo"` (P1:388, AppD:16, P3:161, p3-insert:1, P3 tex/PDF). "no detected specificity over placebo" appears only in I1/WITHDRAWN/history context (P1:371, P3:5, R1-main-results.md:75/106, the integration-critic report, deviations log). "placebo reproduces almost the entire gain" only inside the integration critic report. No active use in any EN body.
4. **Old audit name.** `parent_r1_xv_placebo_contrast` has no active citation in any paper, review fragment, ledger or release card. It appears only as history (integration critic report; the rename row in the deviations log).
5. **FRED no-redistribution.** Same statement in `DATA-SOURCES.md:97,131`, `release/hf-evidence-card.md:81`, `release/nc-deposit/README.md:34,64`, `release/nc-deposit/LICENSE-FRED`, `.zenodo.json` notes, `review/R1-p1-appD-en.md:22`, `review/R1-replication-section-en.md:18`, P3:161 (and tex/PDF). No file uses "FRED public domain" as a redistribution licence claim; `LICENSE-FRED:34–46` and `planning/LICENSE-audit.md` §7.4 mention per-series public-domain status only to explain that FRED Terms §II governs and overrides it.
6. **Binance carve-out (5 groups).** Identical enumeration — `data/r1/cache_*_seed*_d.npz`, `data/r1/registry.json`, `results/r1/r1_choices_*.json`, `results/r1/q1_inventory.json`, `results/r1/r1_result.json` → CC BY-NC-SA 4.0 — in `DATA-SOURCES.md:113–120`, `release/hf-evidence-card.md:89–95`, `.zenodo.json` notes, `planning/LICENSE-audit.md:153`. `release/nc-deposit/README.md:62` says "five Binance-derived groups" and defers to DATA-SOURCES §6. The exception is SUPPLEMENTARY-README (finding M2 below).
7. **CI captions.** R1 caption is "single seed-pooled cluster-bootstrap interval — seeds pooled within cluster, not resampled, conditional on seeds 0/1/2 — not a mean of per-seed endpoint pairs" at P1:379, P3:152, replication:5, AppD:7. P3:85 (λ/oracle) is untouched and still correctly reads "means of per-seed 95% bootstrap endpoint pairs".
8. **Numbers vs shipped JSON.**
   - Main table (P1:383–386, AppD table, replication:9–12; P3 Table 6 at 4 d.p.) vs `results/r1/r1_result.json`: Δ_X / L / U and Δ_placebo / L / U, m, n_clusters, verdict — all match for S1–S4.
   - P1:388 Δ_placebo quotes +0.00463 [+0.00228, +0.00693], +0.00830 [+0.00548, +0.01165], +0.00710 [+0.00354, +0.01084] — match.
   - Ratios: Δ_min/Δ_X = 2.29 / 1.19 / 1.44 and Δ_min/Δ_placebo = 2.16 / 1.20 / 1.41 on S1/S3/S4 → "1.2–2.3×" is correct.
   - Post-hoc contrast S1 −0.00026 [−0.00078, +0.00027], S2 −0.00227 [−0.01202, +0.00564], S3 +0.00010 [−0.00038, +0.00057], S4 −0.00014 [−0.00099, +0.00071] vs `audits/parent_r1_placebo_minus_x.json` seed_mean — match; and d_X − d_placebo from `r1_result.json` equals the audit delta on all four strata.
   - Choice-overlap shares (P1:388: S1 93.4%, S2 80.8%, S3 98.5%, S4 95.1%; XV 52–75%) — match the audit JSON.
   - Absolute levels (S1/S2 heads below best fixed; S3/S4 XV above it) vs `audits/parent_r1_absolute_levels.json`: XV − best_fixed = −0.00838 / −0.00821 / +0.00472 / +0.01853 — match.
   - Pooled descriptive X +0.00342, placebo +0.00406 — match.
   - Synthetic A: Δ_X +0.01495 [+0.00998, +0.02021], Δ_placebo +0.01739 [+0.01213, +0.02301] — match `audits/arch_close_scripts/ab_run/a_result.json`.
9. **Referenced audits exist.** `audits/parent_r1_placebo_minus_x.{py,json}`, `audits/parent_r1_absolute_levels.{py,json}`, `audits/parent_r1_blindness_hygiene.{py,json}`, `audits/parent_r1_posthoc_check.py`, `audits/r1_scripts/{run_r1,recheck}.py`, `deviations.log`, `recheck.log`, `review/R1-main-results.md` — all present, all in MANIFEST with matching hashes, and all three JSONs listed under C14 `artifacts` with matching SHA prefixes.
10. **PDF hygiene.** P1 PDF = 29 pages (References start p. 28); P3 PDF = 9 pages, body ends on p. 8 (the Lessons/Reproducibility text closes on p. 8; p. 9 carries only the Ethics/Reproducibility tail and References). CJK = 0 and Cyrillic = 0 in both (fitz scan over full text). P3 PDF was rebuilt at 12:28 after the tex edit; it contains `placebo−X`, `parent_r1_placebo_minus_x` and the FRED no-redistribution sentence.

---

## Findings

### M1 — MAJOR — P2 PDF is stale and still carries the withdrawn I1 wording

- **Where:** `paper/latex/p2/main.pdf` (mtime 11:33) vs `paper/latex/p2/main.tex` / `p2_body.tex` (mtime 12:26).
- **Quote (PDF p. 12, Limitations item 10):** "with no detected specificity of the learned verifier over a permuted-verifier placebo at the achieved resolution (post-hoc paired XV−placebo CIs contain zero; results/r1/r1_result.json, audits/parent_r1_xv_placebo_contrast.json; …)". The same PDF's version note reads "(v0.4.10)".
- **Why defect:** the markdown source (`paper/P2-draft-en.md:259`) and the tex (`main.tex:624`, v0.4.11) already carry the corrected text, but the shipped PDF was not rebuilt. So the P2 PDF — a deliverable — states the withdrawn claim, cites the withdrawn audit name as an active reference, and reports the wrong version. This is exactly the I1 BLOCKER surviving in one artefact.
- **Fix:** rebuild `paper/latex/p2/main.pdf` from the current tex (`python paper/latex/build_latex.py p2 && tectonic main.tex`), then re-verify: PDF text must contain "placebo-arm-minus-X", "parent_r1_placebo_minus_x", "v0.4.11", and must not contain "xv_placebo_contrast" or "no detected specificity".

### M2 — MAJOR — SUPPLEMENTARY-README does not carry the carve-out or the FRED decision that DATA-SOURCES says it mirrors

- **Where:** `release/SUPPLEMENTARY-README.md` (generated by `tools/build_supplementary.py`), vs `DATA-SOURCES.md:124–125`.
- **Quote:** DATA-SOURCES: "The same carve-out is mirrored in `release/SUPPLEMENTARY-README.md`, `.zenodo.json` notes and `release/hf-evidence-card.md`." Actual README (HEAD, lines 4598–4600): grep for `carve`, `NC-SA`, `redistributed`, `FRED raw` returns 0 hits; the Licences section reads "Generated data artifacts: CC-BY-4.0 (`LICENSE-DATA`)" with no carve-out; the "Omitted from this archive" section says the R1 raw data is excluded only "to respect the supplementary size limit and licence terms".
- **Status at review time:** the parent is concurrently regenerating this file (working tree shows a 4 513-line change, the Licences section is now at line 85 and still has no carve-out or FRED sentence). Re-check after that regeneration lands; the finding stands until the generated text actually contains both statements.
- **Why defect:** the supplementary archive ships the five Binance-derived groups (choices, q1_inventory, r1_result, cache_*_d.npz) and lists `data/r1/raw/fred/*.csv` as omitted without the §II reason. A reader of the archive's own licence section is told everything generated is CC-BY-4.0, which is the claim the carve-out exists to retract. The deviations log F1–F5 row and `review/R1-main-results.md:108` also state the carve-out was added to SUPP-README, so the record overstates what was done.
- **Fix:** add a carve-out paragraph and a FRED no-redistribution sentence to the Licences template in `tools/build_supplementary.py` (the same text as hf-evidence-card.md:89–95 and :81), regenerate the README and the three zips, and re-run the internal MANIFEST check.

### m1 — MINOR — residual pre-I1 sentence contradicts line 27 of the same report

- **Where:** `review/R1-main-results.md:21` (still present in HEAD 56ea472 and in the in-flight working tree; the parent's follow-up edits touch other lines).
- **Quote:** "Placebo-контроль даёт почти тот же прирост (0.00463): отличие выученного V от перемешанного V не обнаружено при данной мощности (см. контраст ниже), эквивалентность не доказана."
- **Why defect:** the report's own line 27 and the finding table (line 106) state that the XV−placebo contrast is statistically positive on S1/S3/S4 (L = +0.00228 > 0 on S1). "Не обнаружено" is the withdrawn reading and the "см. контраст ниже" pointer now leads to the placebo−X contrast, which measures a different quantity. Internal contradiction in the report the articles cite as the full R1 record.
- **Fix:** replace with "прирост над placebo-контролем статистически положителен (Δ_placebo = 0.00463, L = +0.00228 > 0), но в ~2.2 раза ниже Δ_min" (and analogous one-clause notes for S3/S4 are fine as they are).

### m2 — MINOR — claim ledger still records the pre-I1 paper versions

- **Where:** `src/p1_build_claim_ledger.py:259,264,265` → `results/p1/claim_ledger.json`.
- **Quote:** `draft_version` = "P1 v0.4.13 / P2 v0.4.10 / P3 v0.4.11"; `protocol_ref` = "P1 v0.4.13 Appendix D; P3 v0.4.11 Table 6; P2 v0.4.10 limitations #10"; `publication_formats` likewise.
- **Why defect:** the ledger is the claim-to-source index; it points at versions that predate the I1/I2 corrections, so a reader following it lands on text that no longer matches the current papers.
- **Fix:** bump to P1 v0.4.14 / P2 v0.4.11 / P3 v0.4.12 in the builder and rebuild (`make p1_ledger`).

### m3 — MINOR — MANIFEST does not verify

- **Where:** `MANIFEST` (5194 lines).
- **Quote:** `shasum -a 256 -c MANIFEST` on HEAD → FAILED for `.gitignore`, `Makefile`, `audits/r1_scripts/deviations.log`, `review/R1-main-results.md` (5 190 / 5 194 OK). On the in-flight working tree the picture is different: the parent has regenerated figures and the ledger and rebuilt MANIFEST (5 195 lines), and the remaining 31 failures are all figure PDFs plus `results/p1/claim_ledger.json`.
- **Why defect:** `make verify_manifest` fails, so the integrity gate does not pass on the current tree. On HEAD this is simply staleness (edits after the last MANIFEST build); in the working tree the 30 figure PDFs have identical byte sizes but different hashes, i.e. they were rewritten by `make p1_figures`/p2/p3 with embedded timestamps or IDs, which makes any MANIFEST over them unstable across rebuilds. Either way the gate is red right now.
- **Fix:** after M1/M2/m1/m2 and the in-progress edits are committed, `make p1_manifest` and `make verify_manifest` (expect all OK). If the figure PDFs keep failing after a clean rebuild, make the figure export deterministic (fixed `CreationDate`/`ModDate` metadata in the matplotlib/cairosvg backends) or exclude `paper/figures/*.pdf` from MANIFEST the same way `release/` and the preprint builds already are.

### m4 — MINOR — stale audit file still shipped

- **Where:** `audits/parent_r1_xv_placebo_contrast.json` (tracked in git, listed in MANIFEST, present in all three `release/*.zip`).
- **Why defect:** it is byte-identical in content to `parent_r1_placebo_minus_x.json` except that it lacks the `contrast_definition` field, so it carries the mislabel without the correction. No paper cites it any more, but it ships under the old, wrong name.
- **Fix:** either delete it (and rebuild MANIFEST/zips), or keep it as a historical artefact with a one-line `superseded_by` note. Deleting is cleaner since the rename is fully logged in the deviations log.

### m5 — MINOR — post-hoc CI construction under-described in the audit JSON

- **Where:** `audits/parent_r1_placebo_minus_x.json` field `ci`.
- **Quote:** "two-sided 95% percentile, cluster bootstrap (equal cluster weight)".
- **Why defect:** the articles (P1:388, AppD:16) describe this interval as "seed-mean of per-seed endpoint pairs", which is what the script does and what `R1-main-results.md` item 12 documents; the JSON field does not say so, which is the kind of gap that produced I2 in the first place. Not a contradiction, an under-specification.
- **Fix:** extend the `ci` string to "… per seed, then endpoints averaged over seeds 0/1/2 (seed effect not resampled)" and regenerate via `make r1_posthoc_check`.

---

## Not a defect (checked, no action)

- P1 PDF has no "v0.4.14" string: the build strips the version banner and Status footer by design (`build_latex.py:179–191`); the version lives in the markdown source only.
- `data/r1/provenance.json` still labels the four FRED series `per-series (audit before release)`: it is a fetch-time record; the decision is in `LICENSE-FRED` and `LICENSE-audit.md` §7.4.
- `.zenodo.json` top-level `license: cc-by-4.0` is kept while the notes carry the per-file carve-out; Zenodo has no per-file field, and the notes are explicit. Acceptable, but see M2 for the README.
