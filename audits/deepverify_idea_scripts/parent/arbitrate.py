"""DEEP-VERIFY IDEA parent arbitration (glm-5.4 synth layer).

Independent re-checks of the load-bearing leaf findings A1-A4, M4 (MASE),
M5 (P2 codes). Reads only tracked files; never touches eval splits.
Run from repo root:
  /Users/sergeiklishin/lqm-prototype/.venv/bin/python -B audits/deepverify_idea_scripts/parent/arbitrate.py
"""
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ok = True


def check(name: str, cond: bool, evidence: str) -> None:
    global ok
    ok &= bool(cond)
    print(f"[{'OK ' if cond else 'FAIL'}] {name}: {evidence}")


# --- M3 / A4: OOF folds exclude the validated fold, folds are month-NUMBER mod 5
run_r1 = (ROOT / "audits/r1_scripts/run_r1.py").read_text().split("\n")
code = "\n".join(run_r1)
check("M3 fold rule is month-number mod 5",
      "int(month_of(tk)[5:7]) % 5" in code and "temporal_folds(" not in code.replace("def temporal_folds", ""),
      "run_r1.py:216,244 — `int(month_of(tk)[5:7]) % 5`; common.temporal_folds not called")
check("M3 validated fold excluded from fit",
      "tr = folds_rows != f" in code and "va = folds_rows == f" in code,
      "run_r1.py:133-134 — fit on rows with fold != f; validated rows held out")
# every January of any year -> fold 1; when f=1 validated, no January is in train
check("M3 all Januaries map to fold 1", int("01") % 5 == 1, "int('01')%5 == 1")
p1 = (ROOT / "paper/P1-draft.md").read_text().split("\n")
l399 = p1[398]
check("M3 P1:399 asserts same-calendar-month training",
      "same calendar month of other years" in l399 and "likely no smaller than measured" in l399,
      "P1:399 — the fact is false given run_r1.py:133; counterfactual guarantee unfounded")

# --- M4: MASE denominator is mean-support forecast error ON QUERY, not in-sample
tb = (ROOT / "src/train_b2.py").read_text()
m = re.search(r"def correctness\(pred, qy, sy\):\n(.*?)\n\n", tb, re.S)
body = m.group(1)
check("M4 denominator = |query - mean(support)| on query",
      "np.abs(qy - sy.mean()).mean() + 1e-6" in body,
      "train_b2.py:77-80 — base = mean(abs(qy - sy.mean())) + 1e-6")
for f in ("src/p1_collect_real.py", "src/g8_collect.py"):
    src = (ROOT / f).read_text()
    has = "np.abs(qy - sy.mean()).mean() + 1e-6" in src or "from train_b2 import" in src and "correctness" in src
    check(f"M4 {f} consistent", has, f"{f} uses identical definition / imports train_b2.correctness")
check("M4 P1:37 says 'in-sample naive-forecast MAE'",
      "in-sample naive-forecast MAE" in p1[36],
      "P1:37 — mislabels the metric; frozen numbers must not change")
check("M4 common.py imports train_b2 correctness",
      "from train_b2 import task_features, correctness" in (ROOT / "audits/r1_scripts/common.py").read_text(),
      "common.py — R1 correctness identical to train_b2 definition")

# --- M5: formal tabular verdict vs P2/ledger wording
g = json.loads((ROOT / "results/gates/g0v3_verdict.json").read_text())
check("M5 g0v3 final.tabular == INCONCLUSIVE", g["final"]["tabular"] == "INCONCLUSIVE",
      f"results/gates/g0v3_verdict.json:final.tabular = {g['final']['tabular']}")
p2 = (ROOT / "paper/P2-draft-en.md").read_text()
check("M5 P2:141 says INCONCLUSIVE", "INCONCLUSIVE" in p2.split("\n")[140],
      "P2:141 — 'INCONCLUSIVE (fewshot >= 20% blocks the NO-GO branch)'")
check("M5 P2 text elsewhere says 'tabular NO-GO'",
      bool(re.search(r"tabular NO-GO", p2)), "P2:202,219,255 — 'toy-tabular NO-GO' / 'tabular NO-GO'")
led = json.loads((ROOT / "results/p1/claim_ledger.json").read_text())
c12 = next(c for c in led["claims"] if c.get("id") == "C12")
check("M5 ledger C12 says 'toy tabular NO-GO confirmed'",
      "toy tabular NO-GO confirmed on real data" in c12["claim"],
      "claim_ledger.json C12 (line 246) contradicts g0v3 final.tabular")
c14 = next(c for c in led["claims"] if c.get("id") == "C14")
check("M5 ledger C14 says 'adds nothing'",
      "adds nothing over no-verifier" in c14["claim"],
      "C14 (line 293) — 'permuted verifier adds nothing' not supported; equivalence untested")

# --- A2: V_t is 6 columns, X already contains sr/sb/so
comm = (ROOT / "audits/r1_scripts/common.py").read_text()
dim = re.search(r"Returns X \(n_tasks\*6, (\d+)\)", comm).group(1)
check("A2 X has 23 columns", dim == "23", f"common.py:147 — X (n_tasks*6, {dim})")
check("A2 v_signals adds sr/sb/so into X",
      all(k in comm for k in ("sr =", "sb =", "so =")) and "list(sig[t])" in comm,
      "common.py:133-141,164 — sr/sb/so are columns of X")
check("A2 V_t is nt=6 columns, not a scalar",
      "Vtr = np.zeros((ntr_tasks * nt, nt))" in code and "Vtr[va, tj] =" in code,
      "run_r1.py:127,137 — Vtr shape (6N,6); each tool column trained separately")
check("A2 XV ridge gets 29 inputs vs 23",
      "np.column_stack([Xtr_t[:, tj, :], Vtr_t[:, tj]])" in code,
      "run_r1.py:178,194 — XV = X (23) + V_t (6) = 29")

# --- M6: broad novelty claim is REFUTED by full texts
check("M6 P1-related-work broad claim present",
      "не имеет аналогов" in (ROOT / "paper/P1-related-work.md").read_text(),
      "P1-related-work.md:88,154 — broad claim; refuted by Wen/Zhang/Inacio full texts")
check("M6 P3:11 scoping sentence present",
      "does not separate" in (ROOT / "paper/P3-icbinb-en.md").read_text(),
      "P3:11 — should be narrowed to the specific numerical-reranking setting")

print("\nALL OK" if ok else "\nSOME CHECKS FAILED")
raise SystemExit(0 if ok else 1)
