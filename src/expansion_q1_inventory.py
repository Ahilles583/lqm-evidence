"""Queue 1: eligibility inventory for expansion pretraining panel (Beijing PM2.5, Bike cnt).
Protocol: protocols/expansion-pretraining-protocol.md (frozen 5a7bcc1).
NO test outcomes inspected: only timestamps + missingness of the TARGET column.
Outputs results/expansion/q1_inventory.json.
"""
import csv, glob, json, os
from datetime import datetime, timedelta

OUT = "results/expansion"
os.makedirs(OUT, exist_ok=True)
CTX, QRY, EMB = 48, 6, 54

def hour_key(y, m, d, h):
    return datetime(int(y), int(m), int(d), int(h))

# ---------- Beijing ----------
bj = {}  # station -> {hour: pm25 or None}
for f in sorted(glob.glob("data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/*.csv")):
    st = os.path.basename(f).split("_")[2]
    series = {}
    with open(f) as fh:
        for row in csv.DictReader(fh):
            t = hour_key(row["year"], row["month"], row["day"], row["hour"])
            v = row["PM2.5"].strip()
            series[t] = float(v) if v not in ("", "NA") else None
    bj[st] = series

def eligible_origins(series):
    """Origins t0 such that [t0, t0+53h] all present (non-missing) on calendar."""
    ok = []
    times = sorted(series)
    tset = {t for t, v in series.items() if v is not None}
    for t0 in times:
        if all((t0 + timedelta(hours=k)) in tset for k in range(EMB)):
            ok.append(t0)
    return ok

def greedy_nonoverlap(origins, span=EMB):
    used = []
    last_end = None
    for t in sorted(origins):
        if last_end is None or t >= last_end:
            used.append(t)
            last_end = t + timedelta(hours=span)
    return used

bj_report = {}
for st, series in sorted(bj.items()):
    orig = eligible_origins(series)
    nonov = greedy_nonoverlap(orig)
    bj_report[st] = {
        "rows": len(series),
        "missing_pm25": sum(v is None for v in series.values()),
        "eligible_origins": len(orig),
        "max_nonoverlapping_pairs": len(nonov),
        "first": str(min(series)), "last": str(max(series)),
    }

# ---------- Bike ----------
bike = {}
with open("data/expansion/bike/hour.csv") as fh:
    for row in csv.DictReader(fh):
        y, m, d = row["dteday"].split("-")
        t = hour_key(y, m, d, row["hr"])
        bike[t] = float(row["cnt"])  # cnt never missing per readme; verify below
bk_missing_days = 0
all_hours = sorted(bike)
cur = all_hours[0]
while cur <= all_hours[-1]:
    if cur not in bike:
        bk_missing_days += 1
    cur += timedelta(hours=1)
bk_orig = eligible_origins(bike)
bk_nonov = greedy_nonoverlap(bk_orig)

# ---------- calendar split feasibility (60/20/20 by time, embargo 54h) ----------
def split_blocks(nonov, label):
    if not nonov:
        return {"label": label, "error": "no pairs"}
    t0, t1 = nonov[0], nonov[-1]
    total_h = (t1 - t0).total_seconds() / 3600
    cut1 = t0 + timedelta(hours=0.6 * total_h)
    cut2 = t0 + timedelta(hours=0.8 * total_h)
    tr = [t for t in nonov if t + timedelta(hours=EMB) <= cut1]
    dv = [t for t in nonov if t >= cut1 + timedelta(hours=EMB) and t + timedelta(hours=EMB) <= cut2]
    te = [t for t in nonov if t >= cut2 + timedelta(hours=EMB)]
    # distinct 14-day blocks in test period
    blocks = sorted({(t - te[0]).days // 14 for t in te}) if te else []
    return {"label": label, "train_pairs": len(tr), "dev_pairs": len(dv),
            "test_pairs": len(te), "test_14d_blocks": len(blocks),
            "test_span_days": round((te[-1] - te[0]).total_seconds() / 86400, 1) if te else 0}

# Beijing panel-level: pairs across stations, no duplicated station-hour.
# Deterministic allocation: sort all eligible (station, origin), greedy by time
# with per-station occupancy set.
occ = {st: set() for st in bj}
panel = []
cands = []
for st, series in sorted(bj.items()):
    for t in eligible_origins(series):
        cands.append((t, st))
cands.sort()
for t, st in cands:
    hours = {t + timedelta(hours=k) for k in range(EMB)}
    if not (hours & occ[st]):
        # global non-overlap in time across stations? Protocol: no duplicated
        # station-hour; different stations same hour allowed but bootstrap
        # blocks group them. For independence use global time non-overlap too.
        if panel and t < panel[-1][0] + timedelta(hours=EMB):
            continue
        occ[st] |= hours
        panel.append((t, st))

report = {
    "protocol": "expansion-pretraining-protocol.md@5a7bcc1",
    "generated": datetime.now().astimezone().isoformat(),
    "beijing_stations": bj_report,
    "beijing_panel_nonoverlap_pairs": len(panel),
    "beijing_panel_split": split_blocks([t for t, _ in panel], "beijing"),
    "bike": {"rows": len(bike), "missing_calendar_hours": bk_missing_days,
             "eligible_origins": len(bk_orig),
             "max_nonoverlapping_pairs": len(bk_nonov),
             "split": split_blocks(bk_nonov, "bike")},
}
gates = {
    "beijing_pairs_ge_64": len(panel) >= 64,
    "bike_pairs_ge_64": len(bk_nonov) >= 64,
    "beijing_test_blocks_ge_10": report["beijing_panel_split"].get("test_14d_blocks", 0) >= 10,
    "bike_test_blocks_ge_10": report["bike"]["split"].get("test_14d_blocks", 0) >= 10,
}
report["q1_gates"] = gates
report["q1_pass"] = all(gates.values())
json.dump(report, open(f"{OUT}/q1_inventory.json", "w"), indent=1)
print(json.dumps({"panel_pairs": len(panel), "bike_pairs": len(bk_nonov),
                  "gates": gates, "pass": report["q1_pass"]}, indent=1))