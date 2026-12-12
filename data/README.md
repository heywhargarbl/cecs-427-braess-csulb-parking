# Data

Each network is a folder with three CSV files: `nodes.csv`, `edges.csv` and `demand.csv`
(`sioux_falls/` is the exception; it uses the TNTP format).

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
- `csulb/`: the campus network, 30 nodes and 73 edges (see below).
- `sioux_falls/`: benchmark network in TNTP format (network, trips, published
  equilibrium flows, node coordinates). It does not use the CSV layout above.
  Source: https://github.com/bstabler/TransportationNetworks (SiouxFalls folder).
  See `sioux_falls/README.md` for units and citations.
- `measurements/`: field data. **No field data was collected**: every row whose observer is `synthetic` is generated, not observed (see the provenance table). Replace those rows if real measurements are taken.

## The CSULB network (`csulb/`)

**Nodes (30).** 4 entrances (Atherton St north, Palo Verde Ave east, Bellflower Blvd west,
7th St south), 4 perimeter junctions, the South Campus Turnaround (Overflow shuttle stop),
a `TRANSIT` node for people who don't drive, 8 lots as `<LOT>_in` / `<LOT>_park` pairs, and 4
destination buildings (Library, Student Union, Engineering, Liberal Arts).
`x, y` are a **schematic** layout (1 unit is about 130 m), not surveyed coordinates. They are for drawing only: the positions were spread out so labels do not overlap, and the walk times in `edges.csv` are computed from the original layout (`WALK_POS` in `scripts/build_csulb.py`), so moving a node here does not change results.

**Lots.** Capacities are from the CSULB Master Plan parking inventory (as of June 30, 2020),
except the Overflow Lot. G lots are grouped by where their driveways are.

| lot id | what it is | spaces | driveway from | price group |
| --- | --- | --- | --- | --- |
| `PS1` | Pyramid Parking Structure | 2,729 | `J_ATH` | `structure` |
| `PS2` | Palo Verde South Parking Structure | 1,268 | `J_PV` | `structure` |
| `PS3` | Palo Verde North Parking Structure | 1,298 | `J_PV` | `structure` |
| `G11` | General Lot 11 | 341 | `J_ATH` | `general` |
| `GNW` | General Lots 6-10 (G6 844, G7 746, G8 727, G9 371, G10 33) | 2,721 | `J_ATH` and `J_BEL` (Determination Dr links Atherton to Beach Dr) | `general` |
| `GW` | General Lots 1-5 (G1 261, G2 415, G3 232, G4 451, G5 119) | 1,478 | `J_BEL` | `general` |
| `GE` | General Lots 12-14 (G12 628, G13 304, G14 264) | 1,196 | `J_PV` | `general` |
| `OVF` | off-campus Overflow Lot (Gaslamp, about 1 mile) | 1,000 (estimate) | `ENT_7TH`, `J_BEL` | `overflow` |

The 8 lots hold 11,031 student spaces on campus. Not modelled: Employee (E) lots, Resident lots,
General Lot 15 (36 spaces), and small time-limited areas, since students commuting at peak
mostly can't use them. Sources disagree on structure numbering (some newer event guides call the
Pyramid "Parking Structure 2"), so use the names, not the numbers, when talking to PTS.

**Edges (73).** Roads in from each entrance, the perimeter streets in both directions,
a driveway to each lot, one search edge per lot, a walk from every on-campus lot to every
building, the Overflow shuttle plus walks from the Turnaround, and one `alt` edge per entrance.

**Scenarios.**

| name | what it adds |
| --- | --- |
| `connector` | a hypothetical new cross-campus road between Bellflower Blvd and Palo Verde Ave (both directions) |
| `overflow` | the roads to the off-campus Overflow Lot. In Fall 2026 it ran Aug 24 - Sep 24 (the first five weeks) and then closed, so it is off by default. Turn it on for the start of a semester |

To model the Pyramid closing (e.g. summer), pass `closed_lots=["PS1"]`.

**Demand assumptions (`demand.csv`).** 11,200 commuters arriving in the 9-11 AM peak.
That number is an assumption, set just above the 11,031 modelled spaces so the lots are close to
full, as in the first weeks of a semester. Each commuter drives or takes the non-driving `alt` option.
Trips = 11,200 x entrance share x destination share, which assumes destination doesn't depend on entrance.

| entrance | share | | destination | share |
| --- | --- | --- | --- | --- |
| Bellflower Blvd | 35% | | Library | 30% |
| 7th St | 25% | | Engineering | 25% |
| Atherton St | 20% | | Liberal Arts | 25% |
| Palo Verde Ave | 20% | | Student Union | 20% |

**Baseline results** (`solve`, 8,000 iterations, relative gap about 2e-4). These are what-if
comparisons: walk times, search curves and demand are estimates, and the measurements are synthetic.

| scenario | average trip | drivers |
| --- | --- | --- |
| base | 32.29 min | 9,936 |
| `connector` | 32.28 min | 9,935 |
| `overflow` | 30.78 min | 10,479 |
| Pyramid closed (`closed_lots=["PS1"]`) | 33.49 min | 7,661 |
| base, driver numbers fixed (`alt` edges removed) | 44.41 min | 11,200 |
| `connector`, driver numbers fixed | 44.20 min | 11,200 |

**No Braess effect with the official capacities.** The connector road changes the average trip by
less than solver noise (it moves by a few hundredths of a minute either way, depending on the
solver tolerance). With driver numbers fixed, it *shortens* trips (44.41 to 44.20 min).
An earlier version of this network used estimated capacities; there the connector made trips
about 0.3 min longer, but only because it drew more people into driving: induced demand, not Braess.

## Measurements (`measurements/`)

| file | columns |
| --- | --- |
| `search_times.csv` | `lot`, `date`, `arrival_time`, `occupancy` (fraction of spaces taken when the driver arrived, 0-1), `minutes_to_park` (lot entrance to parked), `observer`, `notes` |
| `walk_times.csv` | `from_lot`, `to_building`, `minutes`, `method`, `observer` |
| `capacities.csv` | `lot`, `spaces`, `source` (official or estimate), `notes` |

`occupancy` is needed to fit the search curve: the curve is `t0 * (1 + a * occupancy^b)`.
For real observations, estimate it from a count, the lot's availability sign, or how full the lot looked.
Rows without it are skipped by the fit.

Fit the search curve with `python scripts/fit_measurements.py`. It holds `t0` at 1.5 min and fits `a` and `b`
(least squares on log minutes) on all rows and per lot, and prints values to copy into the `a` and `b`
columns of the search rows in `csulb/edges.csv`. On the current synthetic rows it gives a = 19.6, b = 4.05,
which only recovers the a = 19, b = 4 they were generated from, so `edges.csv` keeps the defaults.

## Where the CSULB numbers came from

| value | source | measured / official / estimated |
| --- | --- | --- |
| Lot and structure names, which side of campus each is on | CSULB PTS lot conversion chart (2018), campus map index, PTS event parking guides | official |
| Capacity of each on-campus lot and structure (`capacity` on search edges, `measurements/capacities.csv`) | CSULB Master Plan, "Parking Inventory and Proposed Changes" table (page 06-22), counts as of June 30, 2020. We use the 2020 totals, not the master plan's proposed new totals | **official** (2020; may have changed since) |
| Campus total of 14,047 spaces (sanity check: the inventory above totals 14,089) | CSU parking annual report 2022-23 | official |
| Overflow Lot location (Gaslamp, about 1 mile), shuttle every 15 min, drop-off at South Campus Turnaround, open Aug 24 - Sep 24, 2026 | PTS "Overflow Parking - Fall 2026" page | official |
| Student semester permit $259 (Fall 2026, structures and general lots) | PTS "Permit Fee Schedule (2026-27)" | official |
| Overflow permit $150 (Overflow Lot Aug 24 - Sep 24, then a regular student permit until Jan 17, 2027; regular price $259) | PTS "Overflow Parking - Fall 2026" page | official |
| Price per trip in `scenarios.PRESETS`: $259 / (15 weeks x 4 days) = $4.32; Overflow $150 / (15 weeks x 4 days) = $2.50 | permit prices above spread over days parked | **estimated** (assumes students park 4 days a week) |
| Overflow Lot capacity (1,000) | team estimate; PTS gives no space count | **estimated** |
| Search curve: t0 = 1.5 min empty, 30 min at capacity (a=19, b=4) | team default | **estimated**. `measurements/search_times.csv` holds 126 **synthetic** rows (observer `synthetic`) generated from this same curve with noise, so fitting them only recovers the assumption |
| Walk times, lot to building | straight-line distance on the original schematic layout (`WALK_POS` in `scripts/build_csulb.py`) at 80 m/min, plus 1 min to leave the lot | **estimated**. `measurements/walk_times.csv` repeats these values, labelled `synthetic` |
| Road t0 (1-5 min) and capacity (1,500-3,000 vehicles in the peak window) | team estimate; road a=0.15, b=4 is the standard BPR curve | **estimated** |
| Shuttle 13.5 min (7.5 min average wait + about 6 min ride) | headway is official; ride time is an estimate | official + estimated |
| Non-driving option: 30 min `alt` + 5 min walk | team assumption | **estimated** |
| Peak demand of 11,200 and the entrance and destination shares | team assumption (see table above) | **estimated** |
| Connector road (`connector` scenario) | hypothetical, for the Braess test | n/a |

Sources:
- CSULB Master Plan parking inventory table (page 06-22, as of June 30, 2020): attached to PR #28
- PTS lot conversion chart: https://www.csulb.edu/sites/default/files/document/parkinglotconversion_chart_2018.pdf
- PTS Overflow Parking - Fall 2026: https://www.csulb.edu/parking-and-transportation-services/article/overflow-parking-fall-2026
- CSULB parking annual report 2022-23: https://www.csulb.edu/sites/default/files/2024/documents/AnnualReport_2022_23_v3.pdf
