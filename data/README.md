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
| type | road, search, walk, shuttle, alt (non-driving option) |
| t0 | time in minutes with no traffic |
| capacity | vehicles (blank for constant-time edges) |
| a, b | curve parameters (blank = team default) |
| lot | lot id, for search edges |
| price_group | which price slider applies, for search edges |
| scenario | blank = always present; a name = only when that scenario is on |

## demand.csv

| column | meaning |
| --- | --- |
| origin, destination | node ids |
| trips | number of commuters |

## Folders

- `braess/`: the textbook 4-node example. 4,000 drivers from S to E;
  S->A and B->E cost x/100 minutes, A->E and S->B cost 45 minutes,
  optional A->B shortcut costing 0. Work out the expected answers by hand first.
- `csulb/`: the campus network. Record where every number came from
  (measured, official, or estimated) in a table below.
- `sioux_falls/`: benchmark network. Download the TNTP files from
  https://github.com/bstabler/TransportationNetworks (SiouxFalls folder).
- `measurements/`: raw field data collected by the team.

## Where the CSULB numbers came from

| value | source | measured / official / estimated |
| --- | --- | --- |
| | | |
