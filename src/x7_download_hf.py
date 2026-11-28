"""X7 step 1c: download Monash datasets via HuggingFace parquet mirror.

Zenodo is network-blocked (403 unusual-traffic, both urllib and curl, api and files).
Mirrors probed per protocol's "one retry per source" rule:
  - zenodo.org: 2 attempts -> 403 (see deviations)
  - forecastingdata.org: hosts only zenodo links, no direct files
  - github TSForecasting repo: only sample.tsf
  - HF autogluon/chronos_datasets parquet mirror: AVAILABLE

chronos_configs used (all map 1:1 to the Monash originals; target float lists,
same series, converted by AutoGluon from the original zips):
  tourism_monthly -> monash_tourism_monthly
  hospital -> monash_hospital
  fred_md -> monash_fred_md
  cif_2016 -> monash_cif_2016
  m3_monthly -> monash_m3_monthly
  nn5_daily (with missing) -> nn5 (chronos name for nn5 daily; only daily NN5 config)

Each parquet -> converted to .tsf-like plain text: data/monash/<name>/<name>.json
with {"series": [[...], ...]} in original file order. SHA-256 over the parquet bytes
AND over the extracted json. MANIFEST.json updated with urls/sha256/bytes/ts.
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
SCR = os.path.expanduser("~/.hermes/cache/scratch/x7")

CFG = {
    "tourism_monthly": "monash_tourism_monthly",
    "hospital": "monash_hospital",
    "fred_md": "monash_fred_md",
    "cif_2016": "monash_cif_2016",
    "m3_monthly": "monash_m3_monthly",
    "nn5_daily": "nn5",
}
BASE = "https://huggingface.co/datasets/autogluon/chronos_datasets/resolve/refs%2Fconvert%2Fparquet/{cfg}/train/0000.parquet"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url, dst, tries=2):
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r, open(dst, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            return True, f"attempt {attempt} ok"
        except Exception as e:
            print(f"  fetch fail attempt {attempt}: {e}")
            time.sleep(2)
    return False, "download failed after retries"


manifest_path = os.path.join(DATA, "MANIFEST.json")
manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {"datasets": {}}
manifest.setdefault("datasets", {})
manifest["generated"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")  # type: ignore[index]
manifest["source"] = "HuggingFace autogluon/chronos_datasets parquet mirror (Zenodo network-blocked 403)"
manifest["verified_against"] = "https://forecastingdata.org/ dataset table (fetched 2026-11-18) + HF monash_tsf loader"

for name, cfg in CFG.items():
    url = BASE.format(cfg=cfg)
    print(f"== {name} ({cfg})")
    pq = os.path.join(SCR, f"{name}.parquet")
    ok, msg = fetch(url, pq)
    if not ok:
        manifest["datasets"][name] = {"config": cfg, "status": msg}
        continue
    # parse parquet with pyarrow env python
    import subprocess
    py = os.path.join(SCR, "x7env/bin/python")
    out_dir = os.path.join(DATA, name)
    os.makedirs(out_dir, exist_ok=True)
    js = os.path.join(out_dir, f"{name}.json")
    code = (
        "import pyarrow.parquet as pq, json, sys\n"
        f"t = pq.read_table({pq!r})\n"
        "cols = t.column_names\n"
        "assert 'target' in cols and 'id' in cols, cols\n"
        "ids = t.column('id').to_pylist()\n"
        "tgt = t.column('target').to_pylist()\n"
        f"series = [ [float(x) for x in tg] if tg is not None else [] for tg in tgt ]\n"
        f"json.dump({{'ids': ids, 'series': series}}, open({js!r}, 'w'))\n"
        "print('n_series', len(series), 'lens', min(map(len,series)), max(map(len,series)))\n"
    )
    r = subprocess.run([py, "-c", code], capture_output=True, text=True)
    print(" ", r.stdout.strip(), r.stderr.strip()[:200])
    if r.returncode != 0:
        manifest["datasets"][name] = {"config": cfg, "status": "parquet parse failed", "url": url}
        continue
    entry = {
        "config": cfg, "url": url,
        "parquet_sha256": sha256_file(pq), "parquet_bytes": os.path.getsize(pq),
        "json_sha256": sha256_file(js), "json_bytes": os.path.getsize(js),
        "downloaded": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "status": "ok (HF parquet mirror; original zenodo zip unreachable from this network)",
    }
    manifest["datasets"][name] = entry

with open(manifest_path, "w") as f:
    json.dump(manifest, f, indent=2)
print("MANIFEST written:", manifest_path)
