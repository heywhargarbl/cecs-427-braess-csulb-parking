"""Regenerate data/csulb/nodes.csv, edges.csv and demand.csv.

Run from the repo root:  python scripts/build_csulb.py [output_folder]

Lot capacities (except the Overflow Lot) are official counts from the CSULB
Master Plan parking inventory; everything else is a team estimate or
assumption (see the provenance table in data/README.md). Change a value here,
rerun, then rerun scripts/synth_measurements.py and commit the regenerated
CSVs. Positions are schematic (1 unit ~ 130 m). Uses only the standard library.
"""
import csv, math, sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else "data/csulb")

nodes = [
    # id, type, label, x, y
    ("ENT_ATH", "entrance", "Atherton St entrance (north)", 4, 11.5),
    ("ENT_PV", "entrance", "Palo Verde Ave entrance (east)", 11, 7.8),
    ("ENT_BEL", "entrance", "Bellflower Blvd entrance (west)", -1, 6.1),
    ("ENT_7TH", "entrance", "7th St entrance (south)", 6, -0.6),
    ("J_ATH", "intersection", "Atherton St / Merriam Way", 4, 10.7),
    ("J_PV", "intersection", "Palo Verde Ave campus signal", 10, 7),
    ("J_BEL", "intersection", "Bellflower Blvd / State University Dr", 0, 5.3),
    ("J_7TH", "intersection", "7th St / East Campus Dr", 6, 0.6),
    ("TURNAROUND", "intersection", "South Campus Turnaround (shuttle stop)", 5, 1.4),
    ("TRANSIT", "intersection", "Non-driving arrival (bus / bike / carpool drop-off)", 2.5, 0.2),
    ("PS1_in", "lot_entry", "Pyramid Structure (PS1) entry", 3.5, 9.9),
    ("PS1_park", "lot_parked", "Pyramid Structure (PS1) parked", 3.5, 9.1),
    ("G11_in", "lot_entry", "Lot G11 entry", 5.5, 10.3),
    ("G11_park", "lot_parked", "Lot G11 parked", 5.5, 8.7),
    ("PS3_in", "lot_entry", "Palo Verde North Structure (PS3) entry", 9.3, 9),
    ("PS3_park", "lot_parked", "Palo Verde North Structure (PS3) parked", 8.5, 8.2),
    ("PS2_in", "lot_entry", "Palo Verde South Structure (PS2) entry", 9.3, 6.2),
    ("PS2_park", "lot_parked", "Palo Verde South Structure (PS2) parked", 8.5, 5.4),
    ("GNW_in", "lot_entry", "North-west G lots (G6-G10) entry", 1.5, 8.3),
    ("GNW_park", "lot_parked", "North-west G lots (G6-G10) parked", 2.3, 7.5),
    ("GW_in", "lot_entry", "West G lots (G1-G5) entry", 0.7, 4.5),
    ("GW_park", "lot_parked", "West G lots (G1-G5) parked", 1.5, 3.9),
    ("GE_in", "lot_entry", "East G lots (G12-G14) entry", 9.3, 10.7),
    ("GE_park", "lot_parked", "East G lots (G12-G14) parked", 8.5, 9.8),
    ("OVF_in", "lot_entry", "Overflow Lot (off campus) entry", 8, -1.7),
    ("OVF_park", "lot_parked", "Overflow Lot (off campus) parked", 9, -2.5),
    ("LIB", "building", "University Library", 3.5, 5.9),
    ("USU", "building", "University Student Union", 5, 4.9),
    ("ECS", "building", "Engineering (ECS / VEC)", 6.5, 3.4),
    ("LA", "building", "Liberal Arts", 3, 3.1),
]
pos = {n[0]: (n[3], n[4]) for n in nodes}
# Walk times are measured on the original schematic geometry. The drawing
# positions in `nodes` were spread out so labels do not overlap, which would
# otherwise change these distances.
WALK_POS = {
    "TURNAROUND": (5, 1),
    "PS1_park": (3.5, 8.5),
    "G11_park": (5.5, 8.5),
    "PS3_park": (8.5, 8),
    "PS2_park": (8.5, 6),
    "GNW_park": (2.3, 7.8),
    "GW_park": (1.5, 4),
    "GE_park": (8.5, 9.5),
    "OVF_park": (9, -2.5),
    "LIB": (3.5, 5.5),
    "USU": (5, 4.5),
    "ECS": (6.5, 3),
    "LA": (3, 3),
}
# capacities: CSULB Master Plan Update 2035, parking inventory as of 2020-06-30 (p. 156)
lots = {  # lot id: (capacity, price_group)
    "PS1": (2729, "structure"),
    "PS2": (1268, "structure"),
    "PS3": (1298, "structure"),
    "G11": (341, "general"),
    "GNW": (2721, "general"),  # G6 844, G7 746, G8 727, G9 371, G10 33
    "GW": (1478, "general"),   # G1 261, G2 415, G3 232, G4 451, G5 119
    "GE": (1196, "general"),   # G12 628, G13 304, G14 264
    "OVF": (1000, "overflow"),  # estimate: PTS publishes no space count for the Overflow Lot
}
buildings = ["LIB", "USU", "ECS", "LA"]
entrances = ["ENT_ATH", "ENT_PV", "ENT_BEL", "ENT_7TH"]

ROAD_CAP = 3000  # vehicles per 9-11 AM window, one direction (estimate)
edges = []
def road(u, v, t0, cap=ROAD_CAP, scenario=""):
    edges.append((u, v, "road", t0, cap, "", "", "", "", scenario))

# entering campus
road("ENT_ATH", "J_ATH", 1); road("ENT_PV", "J_PV", 1)
road("ENT_BEL", "J_BEL", 1); road("ENT_7TH", "J_7TH", 1)
# perimeter streets, both directions
for u, v, t in [("J_ATH", "J_PV", 3), ("J_ATH", "J_BEL", 4), ("J_BEL", "J_7TH", 4), ("J_7TH", "J_PV", 4)]:
    road(u, v, t); road(v, u, t)
# lot driveways
road("J_ATH", "PS1_in", 1, 1500); road("J_ATH", "G11_in", 1, 1500)
road("J_PV", "PS3_in", 1, 1500); road("J_PV", "PS2_in", 1.5, 1500)
road("J_BEL", "GW_in", 1, 2000)
# Determination Dr runs from Atherton down to Beach Dr, so GNW has two ways in
road("J_ATH", "GNW_in", 1.5, 2000); road("J_BEL", "GNW_in", 2, 2000)
road("J_PV", "GE_in", 1, 1500)
# Overflow lot: only when it is open
road("ENT_7TH", "OVF_in", 3, 2000, "overflow"); road("J_BEL", "OVF_in", 5, 2000, "overflow")
# hypothetical new cross-campus connector road
road("J_BEL", "J_PV", 3, 2000, "connector"); road("J_PV", "J_BEL", 3, 2000, "connector")

# search edges: t0 1.5 min empty; a, b blank -> defaults (30 min at capacity)
for lot, (cap, group) in lots.items():
    edges.append((f"{lot}_in", f"{lot}_park", "search", 1.5, cap, "", "", lot, group, ""))

def walk_min(a, b):
    d = math.dist(WALK_POS[a], WALK_POS[b]) * 130  # metres
    return round((1 + d / 80) * 2) / 2  # 1 min to leave the lot + 80 m/min, nearest 0.5

for lot in lots:
    if lot == "OVF":
        continue
    for bld in buildings:
        edges.append((f"{lot}_park", bld, "walk", walk_min(f"{lot}_park", bld), "", "", "", "", "", ""))
# Overflow: shuttle (avg wait 7.5 of 15-min headway + ~6 min ride), then walk
edges.append(("OVF_park", "TURNAROUND", "shuttle", 13.5, "", "", "", "", "", ""))
for bld in buildings:
    edges.append(("TURNAROUND", bld, "walk", walk_min("TURNAROUND", bld), "", "", "", "", "", ""))
# non-driving alternative from each entrance direction
for ent in entrances:
    edges.append((ent, "TRANSIT", "alt", 30, "", "", "", "", "", ""))
for bld in buildings:
    edges.append(("TRANSIT", bld, "walk", 5, "", "", "", "", "", ""))

# demand: peak (9-11 AM) arrivals, entrance share x destination share (assumptions)
TOTAL = 11200  # ~same occupancy as before: 11,031 modelled student spaces
ent_share = {"ENT_BEL": 0.35, "ENT_7TH": 0.25, "ENT_ATH": 0.20, "ENT_PV": 0.20}
dest_share = {"LIB": 0.30, "USU": 0.20, "ECS": 0.25, "LA": 0.25}
demand = [(e, d, round(TOTAL * es * ds)) for e, es in ent_share.items() for d, ds in dest_share.items()]

def fmt(v):
    return f"{v:g}" if isinstance(v, float) else v

with open(out / "nodes.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "type", "label", "x", "y"])
    w.writerows([[n[0], n[1], n[2], fmt(float(n[3])), fmt(float(n[4]))] for n in nodes])
with open(out / "edges.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["source", "target", "type", "t0", "capacity", "a", "b", "lot", "price_group", "scenario"])
    w.writerows([[fmt(float(c)) if isinstance(c, (int, float)) else c for c in e] for e in edges])
with open(out / "demand.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["origin", "destination", "trips"]); w.writerows(demand)
print(len(nodes), "nodes,", len(edges), "edges,", sum(t for *_, t in demand), "trips")
