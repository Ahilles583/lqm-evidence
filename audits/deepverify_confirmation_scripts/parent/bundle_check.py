"""Parent CONFIRMATION: ZIP composition + version/C14 spot checks (read-only)."""
import hashlib, json, re
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
res = {"zips": {}, "versions": {}}

FRED_RAW = {"VIXCLS", "DGS10", "DCOILWTICO", "DTWEXBGS"}
for i in (1, 2, 3):
    p = ROOT / f"release/p{i}-supplementary.zip"
    z = ZipFile(p)
    names = z.namelist()
    man = {}
    for ln in z.read("MANIFEST").decode().splitlines():
        h, _, n = ln.partition("  ")
        man[n] = h
    bad = [n for n, h in man.items() if hashlib.sha256(z.read(n)).hexdigest() != h]
    raw_fred = [n for n in names if "data/r1/raw/" in n or n.lower().endswith(".csv")]
    s2raw = [n for n in names if re.search(r"cache_S2_(dev|eval|train)", n)]
    s2_derived = [n for n in names if "S2_seed" in n]
    twins = [n for n in names if "parent_r1_xv_placebo_contrast" in n]
    res["zips"][p.name] = {
        "bytes": p.stat().st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        "members": len(names),
        "manifest_entries": len(man),
        "manifest_mismatch": bad,
        "manifest_covers_all": set(man) == set(names) - {"MANIFEST"},
        "raw_fred_csv": raw_fred,
        "s2_raw_caches": s2raw,
        "s2_derived": s2_derived,
        "superseded_twin": twins,
        "readme_same_as_repo": z.read("SUPPLEMENTARY-README.md") == (ROOT / "release/SUPPLEMENTARY-README.md").read_bytes(),
    }

led = json.loads((ROOT / "results/p1/claim_ledger.json").read_text())
c14 = next(c for c in led["claims"] if c["id"] == "C14")
res["versions"] = {
    "ledger_draft_version": led.get("draft_version"),
    "P1": (ROOT / "paper/P1-draft.md").read_text().splitlines()[2][:120],
    "P2": (ROOT / "paper/P2-draft-en.md").read_text().splitlines()[2][:120],
    "P3": (ROOT / "paper/P3-icbinb-en.md").read_text().splitlines()[2][:120],
    "C14": c14,
}
p1 = (ROOT / "paper/P1-draft.md").read_bytes().splitlines(True)
appd = (ROOT / "review/R1-p1-appD-en.md").read_bytes()
# B03: Appendix D boundaries shift with paper edits; locate the heading and
# keep the preceding blank line (historical 24-line convention preserved).
start = next(i for i, ln in enumerate(p1) if ln.startswith(b"## Appendix D."))
res["appD"] = {
    "equal_to_P1_appendixD_to_eof": b"".join(p1[start - 1:]) == appd,
    "appendixD_start_line_1based": start + 1,
    "bytes": len(appd),
    "sha256": hashlib.sha256(appd).hexdigest(),
}
(OUT / "bundle_check.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
for k, v in res["zips"].items():
    print(k, v["bytes"], "sha", v["sha256"][:16], "members", v["members"], "man", v["manifest_entries"],
          "mismatch", v["manifest_mismatch"], "covers", v["manifest_covers_all"])
    print("   raw/CSV", v["raw_fred_csv"], "S2 raw", v["s2_raw_caches"], "twin", v["superseded_twin"],
          "readme", v["readme_same_as_repo"])
    print("   S2 derived", v["s2_derived"])
print("versions", res["versions"]["ledger_draft_version"], "| P1", res["versions"]["P1"][:40],
      "| P2", res["versions"]["P2"][:40], "| P3", res["versions"]["P3"][:40])
print("appD", res["appD"])
print("C14 recheck:", {k: v for k, v in res["versions"]["C14"].items() if k != "artifacts"})
