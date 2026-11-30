# ARCH-CLOSE: драфты для приложений и ограничений

## P1 Appendix B — направление поиска пересечений

**How many evaluation windows overlap training windows?** In D1, matching the suffix of a training window to the prefix of an evaluation window flags 54 of 265 evaluation windows (20.4%). Allowing the reverse alignment as well flags 97 of the same 265 windows (36.6%); this is the share matching in either direction, not the share matching in both. The audit compares observed values after an affine fit, not timestamps. It requires at least eight aligned points, so a shorter intersection cannot be detected. Neither percentage estimates the effect of overlap on the correlation. In a separate exclusion check, removing windows flagged for overlap reduced mean Pearson r for the learned verifier by 0.017. The X10 rebuild uses non-overlapping windows by construction: its inversion verdict does not depend on the direction used in this audit.

[verified] `audits/parent_arch_overlap_check.json:2–8`; `results/p1/claim_ledger.json` (X10). Изменение r — разность `agg_r_nonoverlap` и `agg_r_all` в `audits/parent_x4_d1_overlap_impact.json`, не пересчёт для двунаправленной маски.

## P1 Appendix — чувствительность интервала к единице ресэмплинга

**Same estimate, different uncertainty.** The companion P2-A Tecator comparison illustrates sensitivity to the unit of resampling, not a change of metric. The specialist-minus-joint error contrast is −0.41631 under either analysis. Pooling 108 row–seed observations gives a 95% bootstrap interval of [−0.65985, −0.10566], but each of the 36 test rows appears under multiple seeds. Resampling test rows and keeping all seed evaluations of each sampled row together gives [−0.76550, +0.23242]. We use this row-clustered interval as primary: the point estimate favors the specialist, but the interval also admits a difference in the opposite direction. The pooled interval is a sensitivity comparison, not independent evidence for the sign.

[verified] `audits/parent_g534_check.json:168–178` (pooled); `audits/astra_tecator_rowclustered.json:28–39` (кластеризация по строке).

## P3 Limitations — цена получения оценок

**The cost of choosing is not the cost of scoring.** At λ = 0.05, the direct verifier router improves mean correctness by 0.0145140390 over the trained cost-only policy. Its chosen tools cost 2.09 units on average, versus 2.12 for the policy. The router, however, needs every candidate's prediction before it can choose. Running all candidates costs 24 units, including the selected tool; 2.09 is not an executable budget for this rule. For comparison, the oracle's selected tools cost 3.3278 units on average, and those selected by the family prior cost 3.2222. The prior can choose from its stored family-by-tool profile without running every candidate; the oracle is a hindsight benchmark, not an available policy. These are nominal sequential solver costs, not measured latency or energy. Parallel execution could change elapsed time without removing the need to compute the candidate outputs.

[verified] `audits/parent_g534_check.json:119–126`; `results/p3/p3_results.json:847–870`; стоимость family prior — `audits/w3_scripts/method/w3_d4_costmatched.json:407`.

## P3 Lessons — границы вывода P3-INCONCLUSIVE

**P3-INCONCLUSIVE.** On this synthetic routing pool, adding the learned verifier to the training reward improved mean correctness by 0.0004 relative to the cost-only policy. A verifier-free rule using only the training mean for each family and tool improved correctness by 0.0019 relative to the same baseline. Neither gain reached the prespecified threshold of 0.02. No additional routing gain over the family-prior null was demonstrated. We have no paired confidence interval for the learned-minus-prior contrast: the interval for the learned policy versus the cost-only policy cannot establish that the two gains are indistinguishable. In particular, the reward-trained policy does not see instance scores when it chooses a tool. Its result does not establish that the scores lack instance information or that a policy with access to paid-for outputs could not use them.

[verified] `results/p3/p3_results.json:847–895` (pooled, baseline `0.0`); `audits/parent_g534_check.json:99–105,192–202` (исправленный baseline); `paper/P3-icbinb-en.md`, Lessons, пункты 3–5.

**Примечание о происхождении чисел.** В четырёх основных JSON нет всех запрошенных полей: для изменения r, кластерного интервала Tecator и цены family prior указаны дополнительные поставляемые JSON. Это архивные значения, не новые опыты.
