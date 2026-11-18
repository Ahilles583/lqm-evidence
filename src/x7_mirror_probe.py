"""X7 step 1b: alternative download mirrors (Zenodo blocked: 403 unusual-traffic, network-wide).

Mirrors tried in order per protocol "one retry per source, then substitute+log":
  1. zenodo.org (2 attempts, failed 403)
  2. forecastingdata.org (serves the same zips: record links point to zenodo, but the site
     itself hosts files) -- check for direct file links
  3. github.com/rakshitha123/TSForecasting (only sample.tsf, no datasets)
  4. HuggingFace mirrors of Monash zips (monash_tsf loader downloads from zenodo;
     but HF hub may host parquet copies in refs/convert/parquet)
This script: probe forecastingdata.org file links + HF parquet availability.
"""
import json, os, re, urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
SCR = os.path.expanduser("~/.hermes/cache/scratch/x7")

html = open(os.path.join(SCR, "fdg.html"), encoding="utf-8", errors="ignore").read()
# direct file links (non-zenodo)
links = re.findall(r'href="([^"]+)"[^>]*>[^<]*</a>', html)
zip_links = [l for l in set(links) if l.lower().endswith(('.zip', '.tsf')) or 'dataset' in l.lower()]
print("fdg.org direct zip/tsf links:", zip_links[:20])
print("n_links_total", len(set(links)))

# HF datasets-server parquet probe for the 5 resolvable names + m3
names = ["m3_monthly", "tourism_monthly", "hospital", "fred_md", "nn5_daily", "cif_2016"]
for n in names:
    url = f"https://datasets-server.huggingface.co/parquet?dataset=Monash-University/monash_tsf&config={n}"
    try:
        req = urllib.request.Request(url, headers=UA)
        data = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
        urls = [f.get("url") for f in data.get("parquet_files", [])]
        print(f"{n}: parquet files: {len(urls)}", urls[:2])
    except Exception as e:
        print(f"{n}: parquet probe fail: {e}")

# also autogluon mirror on HF: autogluon/chronos_datasets
for n in ["monash_m3_monthly", "monash_tourism_monthly", "monash_hospital", "monash_fred_md", "monash_nn5_daily", "monash_cif_2016"]:
    url = f"https://datasets-server.huggingface.co/parquet?dataset=autogluon/chronos_datasets&config={n}"
    try:
        req = urllib.request.Request(url, headers=UA)
        data = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
        urls = [f.get("url") for f in data.get("parquet_files", [])]
        print(f"chronos {n}: {len(urls)} files", urls[:2])
    except Exception as e:
        print(f"chronos {n}: fail: {e}")
