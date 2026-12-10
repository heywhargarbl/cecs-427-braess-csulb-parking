# Data

Each network is a folder with three CSV files. Headers are filled in; rows are not.

## nodes.csv

| column | meaning |
| --- | --- |
| id | unique node id, e.g. `PS1_in` |
| type | entrance, intersection, lot_entry, lot_parked, building |
| label | name shown in the app |
| x, y | drawing position only |

## edges.csv

| column | meaning |
| --- | --- |
| source, target | node ids (edges are one-way) |
| type | road, search, walk, shuttle, alt (non-driving option), linear (`t0 + a * flow`, for textbook examples) |
| t0 | time in minutes with no traffic |
| capacity | vehicles (blank for constant-time edges) |
| a, b | curve parameters (blank = team default: road a=0.15, b=4; search a=19, b=4); for `linear`, `a` is minutes added per vehicle and `b` is unused |
| lot | lot id, for search edges |
| price_group | which price slider applies, for search edges |
| scenario | blank = always present; a name = only when that scenario is on |

## demand.csv

| column | meaning |
| --- | --- |
| origin, destination | node ids |
| trips | number of commuters |

## Folders

- `braess/`: the textbook 4-node example. 4,000 drivers from A to B;
  A->C and D->B cost x/100 minutes, C->B and A->D cost 45 minutes,
  optional C->D shortcut costing 0 (scenario `shortcut`). All edges use the
  `linear` type, since the BPR curve can't produce a cost of exactly x/100.
  Expected answers: 65 min without the shortcut, 80 min with it; the social
  optimum with the shortcut sends 1750/1750/500 drivers (64.69 min). 
  Source: Easley & Kleinberg (2010), ch 8.
- `csulb/`: the campus network, 28 nodes and 66 edges (see below).
- `sioux_falls/`: benchmark network in TNTP format (network, trips, published
  equilibrium flows, node coordinates). It does not use the CSV layout above.
  Source: https://github.com/bstabler/TransportationNetworks (SiouxFalls folder).
  See `sioux_falls/README.md` for units and citations.
- `measurements/`: field data. **No field data was collected**: every row whose observer is `synthetic` is generated, not observed (see the provenance table). Replace those rows if real measurements are taken.

## The CSULB network (`csulb/`)

**Nodes (28).** 4 entrances (Atherton St north, Palo Verde Ave east, Bellflower Blvd west,
7th St south), 4 perimeter junctions, the South Campus Turnaround (Overflow shuttle stop),
a `TRANSIT` node for people who don't drive, 7 lots as `<LOT>_in` / `<LOT>_park` pairs, and 4
destination buildings (Library, Student Union, Engineering, Liberal Arts).
`x, y` are a **schematic** layout (1 unit is about 130 m), not surveyed coordinates.

**Lots.** `PS1` Pyramid Structure, `PS2` Palo Verde South, `PS3` Palo Verde North,
`G11`, `GW` (west G lots, combined), `GS` (south G lots, combined), `OVF` Overflow Lot (off campus).
Price groups: `structure` (PS1-3), `general` (G lots), `overflow` (OVF).
Structure numbering follows the PTS lot conversion chart; some newer event guides call the
Pyramid "Parking Structure 2", so use the names, not the numbers, when talking to PTS.

**Edges (66).** Roads in from each entrance, the perimeter streets in both directions,
a driveway to each lot, one search edge per lot, a walk from every on-campus lot to every
building, the Overflow shuttle plus walks from the Turnaround, and one `alt` edge per entrance.

**Scenarios.**

| name | what it adds |
| --- | --- |
| `connector` | a hypothetical new cross-campus road between Bellflower Blvd and Palo Verde Ave (both directions) |
| `overflow` | the roads to the off-campus Overflow Lot (PTS closed it for Fall 2026, so it is off by default) |

To model the Pyramid closing (e.g. summer), pass `closed_lots=["PS1"]`.

**Demand assumptions (`demand.csv`).** 8,000 drivers arriving in the 9-11 AM peak.
That number is an assumption; it is set so the modelled lots are close to full.
Trips = 8,000 x entrance share x destination share, which assumes destination doesn't depend on entrance.

| entrance | share | | destination | share |
| --- | --- | --- | --- | --- |
| Bellflower Blvd | 35% | | Library | 30% |
| 7th St | 25% | | Engineering | 25% |
| Atherton St | 20% | | Liberal Arts | 25% |
| Palo Verde Ave | 20% | | Student Union | 20% |

**Baseline results** (`solve`, 8,000 iterations, gap of about 1e-4):
average 32.50 min; 32.78 min with `connector` (adding the road makes trips **longer**, a Braess effect);
32.05 min with `overflow`; about 33.4 min with the Pyramid closed. All of these depend on the estimates below.

## Where the CSULB numbers came from

| value | source | measured / official / estimated |
| --- | --- | --- |
| Lot and structure names, which side of campus each is on | CSULB PTS lot conversion chart (2018), campus map index, PTS event parking guides | official |
| Overflow Lot location (about 1 mile, Gaslamp), shuttle every 15 min, drop-off at South Campus Turnaround, closed Fall 2026 | PTS "Overflow Parking" page | official |
| Campus total of 14,047 spaces (sanity check only) | CSU parking annual report 2022-23 | official |
| Structure total of 4,026 spaces (sanity check only) | CSULB master plan, 2008 (dated) | official |
| Capacity of each lot (`capacity` on search edges, `measurements/capacities.csv`) | team estimate, scaled to the totals above | **estimated**: replace with PTS counts |
| Search curve: t0 = 1.5 min empty, 30 min at capacity (a=19, b=4) | team default | **estimated**. `measurements/search_times.csv` holds 108 **synthetic** rows (observer `synthetic`) generated from this same curve with noise, so fitting them only recovers the assumption |
| Walk times, lot to building | straight-line distance on the schematic layout at 80 m/min, plus 1 min to leave the lot | **estimated**. `measurements/walk_times.csv` repeats these values, labelled `synthetic` |
| Road t0 (1-5 min) and capacity (1,500-3,000 vehicles in the peak window) | team estimate; road a=0.15, b=4 is the standard BPR curve | **estimated** |
| Shuttle 13.5 min (7.5 min average wait + about 6 min ride) | headway is official; ride time is an estimate | official + estimated |
| Non-driving option: 30 min `alt` + 5 min walk | team assumption | **estimated** |
| Peak demand of 8,000 and the entrance and destination shares | team assumption (see table above) | **estimated** |
| Connector road (`connector` scenario) | hypothetical, for the Braess test | n/a |

Sources:
- PTS lot conversion chart: https://www.csulb.edu/sites/default/files/document/parkinglotconversion_chart_2018.pdf
- PTS Overflow Parking: https://www.csulb.edu/parking-and-transportation-services/article/overflow-parking-fall-2025
- CSULB parking annual report 2022-23: https://www.csulb.edu/sites/default/files/2024/documents/AnnualReport_2022_23_v3.pdf
