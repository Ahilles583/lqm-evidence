"""R1 fetch per frozen protocol protocols/R1-protocol.md
sha256 5718ffd3b431bccff8cac2776aad01bd50d50c03e74103bbbb56e7ce176bde5c
Stages: registry -> binance -> fred -> uci -> cm -> bc. No outcomes computed.
Run: <venv python> src/r1_fetch.py <stage|all>
"""
from __future__ import annotations
import csv, hashlib, io, json, re, sys, time, zipfile
import urllib.request, urllib.error, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/r1"
RAW = DATA / "raw"
PROV = DATA / "provenance.json"
UA = {"User-Agent": "Mozilla/5.0 (research; contact via repo)"}
VISION = "https://data.binance.vision"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
STABLES = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "EURS", "USDS", "BUSD",
           "UST", "USTC", "GUSD", "PYUSD", "USDD", "FRAX", "LUSD", "SUSD",
           "AEUR", "EURI", "USD1", "XUSD", "EUR", "PAX", "USDT"}
WRAPPED = {"WBTC", "WBETH", "BNSOL", "STETH", "WETH", "CBBTC", "RENBTC"}
POW = {"btc", "ltc", "doge", "dash", "xmr", "zec", "etc", "bch"}
CM_ASSETS = ["btc", "eth", "ltc", "doge", "xrp", "dash", "xmr", "zec",
             "etc", "bch", "ada", "trx"]
FRED_IDS = ["VIXCLS", "DGS10", "DCOILWTICO", "DTWEXBGS"]
MONTHS_PRE = [f"{y}-{m:02d}" for y in (2020, 2021) for m in range(1, 13)]
MONTHS_EVAL = [f"{y}-{m:02d}" for y in range(2022, 2027)
               for m in range(1, 13) if (y, m) <= (2026, 11)]


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def prov_load():
    return json.loads(PROV.read_text()) if PROV.exists() else {"sources": []}


def prov_add(rel, url, sha, license_, extra=None):
    p = prov_load()
    p["sources"] = [s for s in p["sources"] if s["path"] != rel]
    e = {"path": rel, "url": url, "sha256": sha,
         "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "license": license_}
    if extra:
        e.update(extra)
    p["sources"].append(e)
    tmp = PROV.with_suffix(".tmp")
    tmp.write_text(json.dumps(p, indent=2))
    tmp.replace(PROV)


def get(url, timeout=60, retries=4):
    for a in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                raise
            if a == retries - 1:
                raise
            time.sleep(2 ** a)
        except Exception:
            if a == retries - 1:
                raise
            time.sleep(2 ** a)
    raise RuntimeError("unreachable: retries exhausted")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fetch_file(rel, url, license_, verify_checksum=False, extra=None):
    url = urllib.parse.quote(url, safe=":/?=&")
    dst = RAW / rel
    if dst.exists():
        p = prov_load()
        if any(s["path"] == f"data/r1/raw/{rel}" for s in p["sources"]):
            return dst.read_bytes()
    b = get(url, timeout=300 if verify_checksum else 60)
    if verify_checksum:
        cs = get(url + ".CHECKSUM").decode().split()[0].strip()
        if sha(b) != cs:
            raise RuntimeError(f"CHECKSUM mismatch {rel}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(b)
    prov_add(f"data/r1/raw/{rel}", url, sha(b), license_, extra)
    return b


def s3_list(prefix, delimiter=None, max_keys=1000):
    keys, prefixes, marker = [], [], ""
    while True:
        u = f"{S3}?prefix={urllib.parse.quote(prefix)}&max-keys={max_keys}"
        if delimiter:
            u += f"&delimiter={delimiter}"
        if marker:
            u += f"&marker={urllib.parse.quote(marker)}"
        xml = get(u).decode()
        keys += re.findall(r"<Key>([^<]+)</Key>", xml)
        prefixes += re.findall(r"<Prefix>([^<]+)</Prefix>", xml)
        if "<IsTruncated>true</IsTruncated>" not in xml:
            break
        nm = re.search(r"<NextMarker>([^<]+)</NextMarker>", xml)
        marker = nm.group(1) if nm else keys[-1]
    return keys, prefixes


def month_from_key(k):
    m = re.search(r"(\d{4}-\d{2})\.zip$", k)
    return m.group(1) if m else None


def quote_volumes(zbytes):
    out = []
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
        name = z.namelist()[0]
        for row in csv.reader(io.TextIOWrapper(z.open(name))):
            if row and row[0].isdigit():
                out.append(float(row[7]))
    return out


def exists_2020_01(sym):
    """Listing<=2020-01 test via single vision HEAD (monthly archives are
    contiguous from listing; 2020-01 present iff listed<=2020-01).
    Equivalent to the S3 first-key rule in the protocol registry clause."""
    u = (f"{VISION}/data/spot/monthly/klines/{sym}/1h/"
         f"{sym}-1h-2020-01.zip")
    u = urllib.parse.quote(u, safe=":/?=&")
    req = urllib.request.Request(u, headers=UA, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def stage_registry():
    reg_path = DATA / "registry.json"
    if reg_path.exists():
        log("registry exists, skip")
        return json.loads(reg_path.read_text())
    _, prefixes = s3_list("data/spot/monthly/klines/", delimiter="/")
    syms = sorted({p.rstrip("/").split("/")[-1] for p in prefixes
                   if p.rstrip("/").split("/")[-1].endswith("USDT")})
    cands, excluded = [], []
    t0 = time.time()
    for si, s in enumerate(syms):
        base = s[:-4]
        if base in STABLES or base in WRAPPED or re.search(
                r"(UP|DOWN|BULL|BEAR)$", base):
            excluded.append({"symbol": s, "reason": "stable/leveraged/wrapped"})
            continue
        try:
            ok = exists_2020_01(s)
        except UnicodeEncodeError:
            excluded.append({"symbol": s, "reason": "non-ASCII symbol"})
            continue
        except Exception as e:
            log(f"listing retry-fail {s}: {e}; retry once")
            time.sleep(5)
            ok = exists_2020_01(s)
        if not ok:
            excluded.append({"symbol": s, "reason": "no 2020-01 archive "
                             "(listing > 2020-01)"})
        else:
            cands.append(s)
        if si % 50 == 0:
            log(f"listing {si}/{len(syms)} elapsed {time.time()-t0:.0f}s "
                f"cands {len(cands)}")
        time.sleep(0.1)
    log(f"candidates listed<=2020-01: {len(cands)}")
    ranked = []
    for s in cands:
        vols, missing = [], []
        for mo in MONTHS_PRE:
            rel = f"binance/spot/1h/{s}/{s}-1h-{mo}.zip"
            url = f"{VISION}/data/spot/monthly/klines/{s}/1h/{s}-1h-{mo}.zip"
            try:
                b = fetch_file(rel, url, "CC-BY-NC-SA-4.0",
                               verify_checksum=True)
                vols += quote_volumes(b)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    missing.append(mo)
                else:
                    raise
            time.sleep(0.12)
        med = sorted(vols)[len(vols) // 2] if vols else 0.0
        ranked.append({"symbol": s, "median_quote_volume_2020_2021": med,
                       "n_hours": len(vols), "missing_pre_months": missing})
        log(f"{s} med={med:.0f} n={len(vols)} miss={len(missing)}")
    ranked.sort(key=lambda r: -r["median_quote_volume_2020_2021"])
    reg = {"rule": "top-40 USDT spot, listing<=2020-01, median hourly quote "
                 "volume 2020-01..2021-12, exclude stables/leveraged/wrapped",
           "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "protocol_sha256": prov_load()["protocol_sha256"],
           "top40": [r["symbol"] for r in ranked[:40]],
           "ranked": ranked, "excluded": excluded}
    reg_path.write_text(json.dumps(reg, indent=2))
    log(f"registry frozen: {reg['top40'][:5]}...")
    return reg


def stage_binance():
    reg = json.loads((DATA / "registry.json").read_text())
    n = 0
    for s in reg["top40"]:
        for mo in MONTHS_EVAL:
            rel = f"binance/spot/1h/{s}/{s}-1h-{mo}.zip"
            url = f"{VISION}/data/spot/monthly/klines/{s}/1h/{s}-1h-{mo}.zip"
            try:
                fetch_file(rel, url, "CC-BY-NC-SA-4.0", verify_checksum=True)
                n += 1
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    log(f"MISSING {s} {mo} (404, logged for Q1)")
                else:
                    raise
            time.sleep(0.12)
    log(f"binance eval months done, files touched {n}")


def stage_fred():
    for sid in FRED_IDS:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        b = fetch_file(f"fred/{sid}.csv", url, "per-series (audit before release)")
        n = sum(1 for _ in b.decode().splitlines()) - 1
        log(f"FRED {sid}: {n} rows")


def stage_uci():
    url = ("https://archive.ics.uci.edu/static/public/321/"
           "electricityloaddiagrams20112014.zip")
    dst = RAW / "uci321/electricityloaddiagrams20112014.zip"
    if not dst.exists():
        log("UCI 321 downloading (~large)...")
        req = urllib.request.Request(url, headers=UA)
        dst.parent.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256()
        with urllib.request.urlopen(req, timeout=1200) as r, open(dst, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                h.update(chunk)
        prov_add("data/r1/raw/uci321/electricityloaddiagrams20112014.zip",
                 url, h.hexdigest(), "CC-BY-4.0",
                 {"attribution": "UCI ML Repository dataset 321, "
                                 "DOI 10.24432/C58C86"})
    log(f"UCI 321 present: {dst.stat().st_size} bytes")


def stage_cm():
    for a in CM_ASSETS:
        metrics = "TxCnt,AdrActCnt,HashRate" if a in POW else "TxCnt,AdrActCnt"
        url = ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
               f"?assets={a}&metrics={metrics}&frequency=1d&page_size=2000"
               "&start_time=2010-01-01T00:00:00Z&paging_from=start")
        page, rows = 0, 0
        while url:
            rel = f"coinmetrics/{a}_page{page}.json"
            try:
                b = fetch_file(rel, url, "CC-BY-NC-4.0",
                               extra={"attribution": "Coin Metrics Community"})
            except urllib.error.HTTPError as e:
                if e.code == 403 and "HashRate" in url:
                    log(f"CM {a}: HashRate 403, retry without (Q1 exclusion)")
                    url = url.replace(",HashRate", "")
                    continue
                raise
            j = json.loads(b)
            rows += len(j.get("data", []))
            url = j.get("next_page_url")
            page += 1
            time.sleep(0.7)
        log(f"CM {a}: {rows} daily rows, {page} pages")


def stage_bc():
    url = ("https://api.blockchain.info/charts/n-transactions"
           "?timespan=all&format=json&sampled=false")
    b = fetch_file("blockchain_com/n-transactions.json", url,
                   "NO-REDISTRIBUTION (local cross-check only)",
                   extra={"redistribute": False})
    j = json.loads(b)
    log(f"BC n-transactions: {len(j['values'])} points (local only)")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    RAW.mkdir(parents=True, exist_ok=True)
    stages = {"registry": stage_registry, "binance": stage_binance,
              "fred": stage_fred, "uci": stage_uci, "cm": stage_cm,
              "bc": stage_bc}
    order = list(stages) if stage == "all" else [stage]
    for s in order:
        log(f"=== stage {s} ===")
        stages[s]()
    log("DONE")