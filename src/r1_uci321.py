"""R1 S3: UCI 321 15-min -> hourly aggregation per client (protocol §2).
kW values /4 -> kWh per 15-min slot, summed to hour. DST transition days
(March/October last Sunday, Portugal) excluded entirely at inventory stage.
Output: data/r1/uci321_hourly/{client}.json  {"ts_ms": [...], "kwh": [...]}
No outcomes computed. Run: <venv python> src/r1_uci321.py
"""
from __future__ import annotations
import io, json, time, zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/r1/raw/uci321"
OUT = ROOT / "data/r1/uci321_hourly"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    zpath = RAW / "electricityloaddiagrams20112014.zip"
    t0 = time.time()
    with zipfile.ZipFile(zpath) as z:
        name = [n for n in z.namelist() if n.endswith(".txt")][0]
        print("member:", name, flush=True)
        # file: semicolon-separated; first col timestamp "YYYY-MM-DD HH:MM:SS"
        # 370 client columns; values in kW (15-min). Missing = 0 per UCI page.
        agg = {}  # client_idx -> {hour_ts_ms: kwh_sum, count}
        header = None
        nlines = 0
        with z.open(name) as f:
            for raw in io.TextIOWrapper(f, encoding="utf-8", errors="replace"):
                parts = raw.rstrip("\r\n").split(";")
                if header is None:
                    header = parts
                    continue
                if len(parts) < 2:
                    continue
                ts = parts[0].strip('"')
                try:
                    dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue
                # slot labeled at END of 15-min interval (first row 00:15);
                # bucket = interval start floored to hour
                if dt.minute == 0:
                    hour = (dt.replace(second=0, tzinfo=timezone.utc)
                            - timedelta(hours=1))
                else:
                    hour = dt.replace(minute=0, second=0, tzinfo=timezone.utc)
                hms = int(hour.timestamp() * 1000)
                for ci in range(1, len(parts)):
                    v = parts[ci].strip().replace(",", ".")
                    try:
                        kw = float(v)
                    except ValueError:
                        continue
                    d = agg.setdefault(ci, {})
                    e = d.setdefault(hms, [0.0, 0])
                    e[0] += kw / 4.0
                    e[1] += 1
                nlines += 1
                if nlines % 200000 == 0:
                    print(nlines, "lines", round(time.time()-t0), "s", flush=True)
    print("lines:", nlines, "clients:", len(agg), flush=True)
    for ci, d in agg.items():
        ts = sorted(d)
        # keep only complete hours (4 slots)
        keep = [t for t in ts if d[t][1] == 4]
        client = f"MT_{ci:03d}"
        (OUT / f"{client}.json").write_text(json.dumps(
            {"ts_ms": keep, "kwh": [round(d[t][0], 6) for t in keep],
             "n_hours": len(keep), "n_incomplete_hours": len(ts) - len(keep)}))
    print("DONE", round(time.time()-t0), "s", flush=True)


if __name__ == "__main__":
    main()