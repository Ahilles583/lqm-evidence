"""R1 Q1 eligibility inventory — NO outcomes computed.
Protocol: protocols/R1-protocol.md (frozen, sha256 in provenance).
Reads data/r1/raw/*, writes results/r1/q1_inventory.json.
Windows are enumerated (counts only); correctness never computed here.
Run: <venv python> src/r1_inventory.py
"""
from __future__ import annotations
import csv, io, json, time, zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/r1"
RAW = DATA / "raw"
OUT = ROOT / "results/r1"

L_H, H_H, STRIDE_H = 48, 6, 54
L_D, H_D, STRIDE_D = 60, 5, 5
TRAIN_END = {"S1": "2021-06-30", "S3": "2012-06-30"}
DEV = {"S1": ("2021-07-01", "2021-12-31"), "S2": ("2020-01-01", "2021-12-31"),
       "S3": ("2012-07-01", "2012-12-31"), "S4": ("2021-01-01", "2021-12-31")}
EVAL = {"S1": ("2022-01-01", "2026-11-30"), "S2": ("2022-01-01", "2026-11-30"),
        "S3": ("2013-01-01", "2014-12-31"), "S4": ("2022-01-01", "2026-11-30")}


def iso_week(ts):
    d = datetime.fromtimestamp(ts / 1000, tz=timezone.utc)
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def month_key(ts):
    return datetime.fromtimestamp(ts / 1000, tz=timezone.utc).strftime("%Y-%m")


def day_key(datestr):
    return datestr[:7]


def count_windows(ts_list, period, L, H, stride, cluster_fn,
                  business_days=False):
    """ts_list sorted ms timestamps (hourly) or date strings (daily).
    Eligible window: all L+H consecutive slots present. For FRED daily
    (business_days=True) consecutive slots = consecutive business days
    (Mon-Fri grid; holidays make a window ineligible, never spliced)."""
    n = len(ts_list)
    if n < L + H:
        return {"windows": 0, "clusters": {}}
    if isinstance(ts_list[0], str):
        days = [datetime.strptime(t, "%Y-%m-%d") for t in ts_list]
        if business_days:
            def ok(i):
                for j in range(L + H - 1):
                    d0, d1 = days[i + j], days[i + j + 1]
                    exp = d0 + timedelta(days=1)
                    while exp.weekday() >= 5:
                        exp += timedelta(days=1)
                    if d1 != exp:
                        return False
                return True
        else:
            ok = lambda i: all((days[i + j + 1] - days[i + j]).days == 1
                               for j in range(L + H - 1))
        key = lambda i: day_key(ts_list[i + L])
    else:
        step = 3600_000 if period == "1h" else 86400_000
        ok = lambda i: ts_list[i + L + H - 1] - ts_list[i] == (L + H - 1) * step
        key = lambda i: cluster_fn(ts_list[i + L])
    clusters, wins = {}, 0
    for i in range(0, n - L - H + 1, stride):
        if ok(i):
            wins += 1
            k = key(i)
            clusters[k] = clusters.get(k, 0) + 1
    return {"windows": wins, "clusters": clusters}


def hourly_series_from_zips(sym):
    """Merge monthly zips -> {ts_ms: close}; normalize us->ms from 2025."""
    vals = {}
    files = sorted((RAW / "binance/spot/1h" / sym).glob("*.zip"))
    missing_files = []
    for f in files:
        with zipfile.ZipFile(f) as z:
            for row in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                if not row or not row[0].isdigit():
                    continue
                ts = int(row[0])
                if ts > 10**14:  # microseconds
                    ts //= 1000
                vals[ts] = float(row[4])
    return vals, [f.name for f in files]


def inventory_s1():
    reg = json.loads((DATA / "registry.json").read_text())
    per = {}
    for sym in reg["top40"]:
        vals, files = hourly_series_from_zips(sym)
        ts = sorted(vals)
        if not ts:
            per[sym] = {"hours": 0, "error": "no data"}
            continue
        # expected hour grid coverage
        t0, t1 = ts[0], ts[-1]
        expected = (t1 - t0) // 3600_000 + 1
        res = {"hours": len(ts), "expected_hours": expected,
               "missing_hours": expected - len(ts),
               "first": datetime.fromtimestamp(t0/1000, tz=timezone.utc).isoformat(),
               "last": datetime.fromtimestamp(t1/1000, tz=timezone.utc).isoformat(),
               "n_files": len(files)}
        for split, (a, b) in [("dev", DEV["S1"]), ("eval", EVAL["S1"])]:
            ta = datetime.strptime(a, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            tb = datetime.strptime(b, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            ms_a, ms_b = int(ta.timestamp()*1000), int(tb.timestamp()*1000) + 86400_000 - 3600_000
            sub = [t for t in ts if ms_a <= t <= ms_b]
            w = count_windows(sub, "1h", L_H, H_H, STRIDE_H, iso_week)
            res[split] = {"windows": w["windows"],
                          "n_clusters": len(w["clusters"]),
                          "clusters": w["clusters"]}
        per[sym] = res
    return per


def inventory_s2():
    per = {}
    for sid in ["VIXCLS", "DGS10", "DCOILWTICO", "DTWEXBGS"]:
        rows = list(csv.reader(io.StringIO(
            (RAW / "fred" / f"{sid}.csv").read_text())))
        hdr = rows[0]
        dates = [r[0] for r in rows[1:] if len(r) > 1 and r[1] not in (".", "")]
        res = {"obs": len(dates), "first": dates[0], "last": dates[-1]}
        for split, (a, b) in [("dev", DEV["S2"]), ("eval", EVAL["S2"])]:
            sub = [d for d in dates if a <= d <= b]
            w = count_windows(sub, "daily", L_D, H_D, STRIDE_D, None,
                              business_days=True)
            res[split] = {"windows": w["windows"],
                          "n_clusters": len(w["clusters"]),
                          "clusters": w["clusters"]}
        per[sid] = res
    return per


def inventory_s4():
    per = {}
    for d in sorted((RAW / "coinmetrics").glob("*_page0.json")):
        asset = d.name.split("_page")[0]
        rows = []
        for pg in sorted((RAW / "coinmetrics").glob(f"{asset}_page*.json")):
            rows += json.loads(pg.read_text()).get("data", [])
        metrics = sorted({k for r in rows for k in r
                          if k not in ("asset", "time")})
        res = {"rows": len(rows), "metrics_available": metrics}
        for m in metrics:
            dates = sorted(r["time"][:10] for r in rows
                           if r.get(m) not in (None, ""))
            if not dates:
                res[m] = {"obs": 0}
                continue
            cov = {"obs": len(dates), "first": dates[0], "last": dates[-1]}
            # train+dev coverage >=90% eligibility (protocol §2)
            td = [d for d in dates if d <= "2021-12-31"]
            if td:
                d0 = datetime.strptime(td[0], "%Y-%m-%d")
                d1 = datetime.strptime("2021-12-31", "%Y-%m-%d")
                exp = (d1 - d0).days + 1
                cov["train_dev_coverage"] = round(len(td) / exp, 4)
                cov["eligible"] = len(td) / exp >= 0.90
            for split, (a, b) in [("dev", DEV["S4"]), ("eval", EVAL["S4"])]:
                sub = [d for d in dates if a <= d <= b]
                w = count_windows(sub, "daily", L_D, H_D, STRIDE_D, None)
                cov[split] = {"windows": w["windows"],
                              "n_clusters": len(w["clusters"]),
                              "clusters": w["clusters"]}
            res[m] = cov
        per[asset] = res
    return per


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    inv = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "protocol_sha256": json.loads((DATA / "provenance.json").read_text())["protocol_sha256"],
           "note": "Q1 eligibility only; no outcomes, no correctness computed",
           "S1": inventory_s1(), "S2": inventory_s2(), "S4": inventory_s4(),
           "S3": "pending UCI 321 parse (hourly aggregation script)"}
    (OUT / "q1_inventory.json").write_text(json.dumps(inv, indent=2))
    for s in ("S1", "S2", "S4"):
        tot_w = sum(v.get("eval", {}).get("windows", 0)
                    for v in inv[s].values() if isinstance(v, dict))
        cl = set()
        for v in inv[s].values():
            if isinstance(v, dict) and "eval" in v:
                cl |= set(v["eval"].get("clusters", {}))
        print(s, "eval windows:", tot_w, "eval clusters:", len(cl))


if __name__ == "__main__":
    main()