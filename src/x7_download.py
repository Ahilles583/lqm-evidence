"""X7 step 1: download 6 Monash datasets from Zenodo, SHA-256, MANIFEST.json.

Record ids verified against the live HF monash_tsf loader table
(https://huggingface.co/datasets/Monash-University/monash_tsf/raw/main/monash_tsf.py,
fetched 2026-11-18). Protocol table vs live table:
  - tourism_monthly: proto 4656102 -> live 4656096  MISMATCH
  - hospital:        proto 4656014 -> live 4656014  OK
  - fred_md:         proto 4654833 -> live 4654833  OK
  - nn5_daily:       proto 4656148 -> live 4656110  MISMATCH
  - cif_2016_12:     proto 4656222* -> live 4656042 (cif_2016)  MISMATCH (marked * in protocol)
  - m3_monthly:      proto 4656298 -> NOT in HF loader table (M-family absent)  MISMATCH

Per protocol: one retry per source, then substitute with the next small
monthly dataset from the archive table and log in deviations.md BEFORE metrics.
"""
import hashlib, json, os, time, urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
# --- portable repo root (see tools/portable_paths.py) ---
def _lqm_root():
    import os as _os
    _env = _os.environ.get("LQM_EVIDENCE_ROOT")
    if _env:
        return _os.path.abspath(_os.path.expanduser(_env))
    _cur = _os.path.dirname(_os.path.abspath(__file__))
    while True:
        if _os.path.exists(_os.path.join(_cur, "MANIFEST")) and _os.path.exists(
            _os.path.join(_cur, "Makefile")
        ):
            return _cur
        _parent = _os.path.dirname(_cur)
        if _parent == _cur:
            raise RuntimeError("LQM repo root not found (need MANIFEST + Makefile)")
        _cur = _parent


_LQM_ROOT = _lqm_root()
import os  # noqa: E402  (bootstrap guarantees os for joined paths below)
# --- end portable repo root ---

DATA = os.path.join(_LQM_ROOT, "data/monash")
os.makedirs(DATA, exist_ok=True)

# name -> (zenodo record id verified from live HF loader table, zip file name)
TARGETS = {
    "tourism_monthly": ("4656096", "tourism_monthly_dataset.zip"),
    "hospital":        ("4656014", "hospital_dataset.zip"),
    "fred_md":         ("4654833", "fred_md_dataset.zip"),
    "nn5_daily":       ("4656110", "nn5_daily_dataset_with_missing_values.zip"),
    "cif_2016":        ("4656042", "cif_2016_dataset.zip"),
    "m3_monthly":      (None, "m3_monthly_dataset.zip"),  # resolve: proto id -> live page
}
# candidates to resolve m3_monthly: try protocol id 4656298, then known ids
M3_CANDIDATES = ["4656298"]


def fetch(url, dst, tries=2):
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=180) as r, open(dst, "wb") as f:
                f.write(r.read())
            return True, f"attempt {attempt} ok"
        except Exception as e:
            print(f"  fetch fail attempt {attempt}: {e}")
            time.sleep(2)
    return False, "download failed after retries"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


manifest = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "source": "Zenodo / Monash Time Series Forecasting Archive",
            "verified_against": "https://huggingface.co/datasets/Monash-University/monash_tsf/raw/main/monash_tsf.py",
            "datasets": {}}

for name, (rid, zname) in TARGETS.items():
    print(f"== {name} (record {rid})")
    entry = {"protocol_record_id": {"tourism_monthly": "4656102", "hospital": "4656014",
                                    "fred_md": "4654833", "nn5_daily": "4656148",
                                    "cif_2016": "4656222 (marked *, unresolvable)",
                                    "m3_monthly": "4656298"}.get(name)}
    if rid is None:
        # resolve m3_monthly from Zenodo live page (protocol id first)
        ok = False
        for cand in M3_CANDIDATES:
            url = f"https://zenodo.org/record/{cand}"
            try:
                req = urllib.request.Request(url, headers=UA)
                html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
                title = html[html.find("<title>") + 7:html.find("</title>")]
                print(f"  probe {url} -> title: {title!r}")
                if "m3" in title.lower() or "M3" in html[:20000]:
                    rid = cand
                    ok = True
                    break
            except Exception as e:
                print(f"  probe fail: {e}")
        if not ok:
            print("  -> m3_monthly NOT resolved via protocol id; will substitute")
    if rid is None:
        entry["status"] = "unresolved_protocol_id"
        manifest["datasets"][name] = entry
        continue
    url = f"https://zenodo.org/record/{rid}/files/{zname}"
    zpath = os.path.join(DATA, zname)
    ok, msg = fetch(url, zpath)
    entry.update({"url": url, "bytes": os.path.getsize(zpath) if ok else None,
                  "sha256": sha256(zpath) if ok else None,
                  "downloaded": time.strftime("%Y-%m-%dT%H:%M:%S%z") if ok else None,
                  "status": "ok" if ok else msg})  # type: ignore[arg-type]
    manifest["datasets"][name] = entry
    print(f"  {msg}; bytes={entry['bytes']}")

with open(os.path.join(DATA, "MANIFEST.json"), "w") as f:
    json.dump(manifest, f, indent=2)
print("MANIFEST written")
