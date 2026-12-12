"""Run from the repo root:  python scripts/synth_measurements.py [output_folder]
(run build_csulb.py first; walk times are copied from data/csulb/edges.csv)

Synthetic stand-ins for data/measurements/search_times.csv and walk_times.csv.

NOT field data. Search times come from the team default search curve
t = 1.5 * (1 + 19 * occ^4) with an assumed occupancy-vs-time ramp and noise;
walk times are copied from the schematic estimates in data/csulb/edges.csv.
"""
import csv, math, random, sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "data/measurements")
rng = random.Random(427)

# assumed occupancy at 9:00 and 11:00 (structures fill fastest)
RAMP = {"PS1": (0.65, 1.00), "PS2": (0.60, 0.98), "PS3": (0.55, 0.95),
        "G11": (0.70, 1.00), "GNW": (0.60, 0.97), "GW": (0.60, 0.97), "GE": (0.55, 0.95)}
DAYS = ["2026-09-01", "2026-09-02", "2026-09-03"]  # week 2 of Fall 2026, Tue-Thu (Overflow Lot open)
rows = []
for lot, (f0, f1) in RAMP.items():
    for day in DAYS:
        day_shift = rng.uniform(-0.05, 0.05)  # some days are busier
        for k in range(6):
            minute = 20 * k + rng.randint(0, 15)  # 9:00-11:15
            occ = min(1.0, max(0.0, f0 + (f1 - f0) * minute / 120 + day_shift))
            t = 1.5 * (1 + 19 * occ ** 4) * math.exp(rng.gauss(0, 0.25))
            hh, mm = divmod(9 * 60 + minute, 60)
            rows.append([lot, day, f"{hh:02d}:{mm:02d}", f"{occ:.2f}", round(t * 2) / 2, "synthetic",
                         "SYNTHETIC (not observed): default curve + noise; occupancy is assumed"])
with open(root / "search_times.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["lot", "date", "arrival_time", "occupancy", "minutes_to_park", "observer", "notes"])
    w.writerows(rows)

walks = []
with open(root.parent / "csulb" / "edges.csv") as f:
    for e in csv.DictReader(f):
        if e["type"] == "walk" and e["source"] != "TRANSIT":
            lot = e["source"].removesuffix("_park")
            walks.append([lot, e["target"], e["t0"], "estimate: schematic straight-line distance at 80 m/min + 1 min", "synthetic"])
with open(root / "walk_times.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["from_lot", "to_building", "minutes", "method", "observer"])
    w.writerows(walks)
print(len(rows), "search rows,", len(walks), "walk rows")
