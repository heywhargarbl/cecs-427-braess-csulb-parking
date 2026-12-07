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
| a, b | curve parameters (blank = team default); for `linear`, `a` is minutes added per vehicle and `b` is unused |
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
- `csulb/`: the campus network. Record where every number came from
  (measured, official, or estimated) in a table below.
- `sioux_falls/`: benchmark network in TNTP format (network, trips, published
  equilibrium flows, node coordinates). It does not use the CSV layout above.
  Source: https://github.com/bstabler/TransportationNetworks (SiouxFalls folder).
  See `sioux_falls/README.md` for units and citations.
- `measurements/`: raw field data collected by the team.

## Where the CSULB numbers came from

| value | source | measured / official / estimated |
| --- | --- | --- |
| | | |
