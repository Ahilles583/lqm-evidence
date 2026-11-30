"""R1 task builder: train/dev/eval windows per stratum. NO outcomes here.
Mirrors src/r1_inventory.py window rules exactly (full-grid presence).
Emits tasks with support values only (query values never attached here);
run_r1.py joins outcomes AFTER choices are frozen (OPEN-EVAL step).
Cache: data/r1/tasks_{stratum}.json.gz
"""
from __future__ import annotations
import csv, gzip, io, json, sys, zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from r1_calendar import holidays_for_range, next_business_day
DATA = ROOT / "data/r1"
RAW = DATA / "raw"
L_H, H_H, STRIDE_H = 48, 6, 54
L_D, H_D, STRIDE_D = 60, 5, 5
SPLITS = {
    "S1": {"train": ("2020-01-01", "2021-06-30"),
           "dev": ("2021-07-01", "2021-12-31"),
           "eval": ("2022-01-01", "2026-11-30")},
    "S2": {"train": ("2006-01-01", "2019-12-31"),
           "dev": ("2020-01-01", "2021-12-31"),
           "eval": ("2022-01-01", "2026-11-30")},
    "S3": {"train": ("2011-01-01", "2012-06-30"),
           "dev": ("2012-07-01", "2012-12-31"),
           "eval": ("2013-01-01", "2014-12-31")},
    "S4": {"train": ("1900-01-01", "2020-12-31"),
           "dev": ("2021-01-01", "2021-12-31"),
           "eval": ("2022-01-01", "2026-11-30")},
}
SEASON = {"S1": 24, "S2": 5, "S3": 24, "S4": 7}
FREQ = {"S1": "1h", "S2": "daily", "S3": "1h", "S4": "daily"}
FRED_SERIES = ["VIXCLS", "DGS10", "DCOILWTICO", "DTWEXBGS"]
CM_ASSETS = ["btc", "eth", "ltc", "doge", "xrp", "dash",
             "xmr", "zec", "etc", "bch", "ada", "trx"]
CM_METRICS = ["TxCnt", "AdrActCnt", "HashRate"]


def iso_week(ts):
    d = datetime.fromtimestamp(ts / 1000, tz=timezone.utc)
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def ms(datestr, end=False):
    d = datetime.strptime(datestr, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    v = int(d.timestamp() * 1000)
    return v + (86400_000 - 3600_000 if end else 0)


def hourly_windows(series_id, ts, vals, a_ms, b_ms, dst_days=None):
    """ts sorted ms; full-grid L+H presence; cluster = ISO week of target."""
    idx = {t: i for i, t in enumerate(ts)}
    step = 3600_000
    out = []
    for i in range(0, len(ts) - L_H - H_H + 1, STRIDE_H):
        t0 = ts[i]
        if not (a_ms <= t0 and ts[i + L_H + H_H - 1] <= b_ms):
            continue
        ok = True
        for j in range(L_H + H_H):
            t = t0 + j * step
            if t not in idx:
                ok = False
                break
            if dst_days is not None:
                day = datetime.fromtimestamp(t / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
                if day in dst_days:
                    ok = False
                    break
        if not ok:
            continue
        sup = [vals[idx[t0 + j * step]] for j in range(L_H)]
        if max(sup) == min(sup):
            continue
        tgt_ts = t0 + L_H * step
        out.append({"series": series_id, "start_ms": t0,
                    "target_ms": tgt_ts, "cluster": iso_week(tgt_ts),
                    "support": sup,
                    "query": [vals[idx[tgt_ts + j * step]] for j in range(H_H)]})
    return out


def daily_windows(series_id, dates, vals, a, b, business=False):
    days = [datetime.strptime(d, "%Y-%m-%d") for d in dates]
    hol = holidays_for_range(days[0].date(), days[-1].date()) if business else None
    out = []
    n = len(dates)
    for i in range(0, n - L_D - H_D + 1, STRIDE_D):
        if not (a <= dates[i] and dates[i + L_D + H_D - 1] <= b):
            continue
        ok = True
        for j in range(L_D + H_D - 1):
            d0, d1 = days[i + j], days[i + j + 1]
            if business:
                exp = next_business_day(d0.date(), hol)
                if d1.date() != exp:
                    ok = False
                    break
            elif (d1 - d0).days != 1:
                ok = False
                break
        if not ok:
            continue
        sup = vals[i:i + L_D]
        if max(sup) == min(sup):
            continue
        tgt = dates[i + L_D]
        out.append({"series": series_id, "start_date": dates[i],
                    "target_date": tgt, "cluster": tgt[:7],
                    "support": sup,
                    "query": vals[i + L_D:i + L_D + H_D]})
    return out


def load_s1():
    reg = json.loads((DATA / "registry.json").read_text())
    per = {}
    for sym in reg["top40"]:
        vals = {}
        for f in sorted((RAW / "binance/spot/1h" / sym).glob("*.zip")):
            with zipfile.ZipFile(f) as z:
                for row in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                    if not row or not row[0].isdigit():
                        continue
                    t = int(row[0])
                    if t > 10**14:
                        t //= 1000
                    vals[t] = float(row[4])
        ts = sorted(vals)
        per[sym] = (ts, [vals[t] for t in ts])
    return per


def load_s2():
    per = {}
    for sid in FRED_SERIES:
        dates, vals = [], []
        with open(RAW / "fred" / f"{sid}.csv") as f:
            rd = csv.reader(f)
            next(rd)
            for row in rd:
                if len(row) < 2 or row[1] in (".", ""):
                    continue
                dates.append(row[0])
                vals.append(float(row[1]))
        per[sid] = (dates, vals)
    return per


def load_s3():
    inv = json.loads((ROOT / "results/r1/q1_inventory.json").read_text())
    dst = set(inv["S3"]["dst_days_excluded"])
    per = {}
    for client in inv["S3"]["top40"]:
        d = json.loads((DATA / "uci321_hourly" / f"{client}.json").read_text())
        per[client] = (d["ts_ms"], d["kwh"])
    return per, dst


def load_s4():
    inv = json.loads((ROOT / "results/r1/q1_inventory.json").read_text())
    per = {}
    for asset in CM_ASSETS:
        rows = []
        for pg in sorted((RAW / "coinmetrics").glob(f"{asset}_page*.json")):
            rows += json.loads(pg.read_text()).get("data", [])
        rows.sort(key=lambda r: r["time"])
        for m in CM_METRICS:
            cov = inv["S4"].get(asset, {}).get(m)
            if not (isinstance(cov, dict) and cov.get("eligible")):
                continue
            dates = [r["time"][:10] for r in rows if r.get(m) not in (None, "")]
            vals = [float(r[m]) for r in rows if r.get(m) not in (None, "")]
            per[f"{asset}:{m}"] = (dates, vals)
    return per


def build_stratum(s):
    tasks = {"train": [], "dev": [], "eval": []}
    if s == "S1":
        per = load_s1()
        for sid, (ts, vals) in per.items():
            for split, (a, b) in SPLITS[s].items():
                tasks[split] += hourly_windows(sid, ts, vals, ms(a), ms(b, True))
    elif s == "S3":
        per, dst = load_s3()
        for sid, (ts, vals) in per.items():
            for split, (a, b) in SPLITS[s].items():
                tasks[split] += hourly_windows(sid, ts, vals, ms(a), ms(b, True), dst)
    elif s == "S2":
        per = load_s2()
        for sid, (dates, vals) in per.items():
            for split, (a, b) in SPLITS[s].items():
                tasks[split] += daily_windows(sid, dates, vals, a, b, business=True)
    elif s == "S4":
        per = load_s4()
        for sid, (dates, vals) in per.items():
            for split, (a, b) in SPLITS[s].items():
                tasks[split] += daily_windows(sid, dates, vals, a, b, business=False)
    for split in tasks:
        tasks[split].sort(key=lambda t: (t["series"],
                                         t.get("start_ms", 0) or 0,
                                         t.get("start_date", "")))
        for i, t in enumerate(tasks[split]):
            t["idx"] = i
    return tasks


def load_query_map(s):
    """series_id -> ({ts_ms: value} for hourly | {date: value} for daily).
    Used ONLY by run_r1 after choices frozen (OPEN-EVAL)."""
    if s in ("S1", "S3"):
        per = load_s1() if s == "S1" else load_s3()[0]
        return {sid: dict(zip(ts, vals)) for sid, (ts, vals) in per.items()}
    per = load_s2() if s == "S2" else load_s4()
    return {sid: dict(zip(dates, vals)) for sid, (dates, vals) in per.items()}


def main():
    import sys
    strata = sys.argv[1:] or ["S1", "S2", "S3", "S4"]
    for s in strata:
        tasks = build_stratum(s)
        p = DATA / f"tasks_{s}.json.gz"
        with gzip.open(p, "wt") as f:
            json.dump({"stratum": s, "season": SEASON[s], "freq": FREQ[s],
                       "tasks": tasks}, f)
        print(s, {k: len(v) for k, v in tasks.items()},
              "clusters_eval:", len({t["cluster"] for t in tasks["eval"]}),
              flush=True)


if __name__ == "__main__":
    main()