# Sioux Falls benchmark network

Standard benchmark for checking the equilibrium solver against a published answer.
The upstream README says the network is not realistic but is widely used for
debugging traffic-assignment code.

## Files

| file | contents |
| --- | --- |
| `SiouxFalls_net.tntp` | network: 76 directed links (capacity, length, free-flow time, BPR `b` = 0.15, `power` = 4) |
| `SiouxFalls_trips.tntp` | demand: 24 x 24 OD matrix, 360,600 trips in total |
| `SiouxFalls_flow.tntp` | published user-equilibrium link flows and costs (best known solution, relative gap 3.9E-15, objective 42.31335287107440) |
| `SiouxFalls_node.tntp` | node coordinates (made up to match the paper's diagram; for drawing only) |
| `UPSTREAM_README.md` | the upstream folder's README, unchanged |

All files are copied unchanged from upstream commit
[`d1639b4`](https://github.com/bstabler/TransportationNetworks/tree/d1639b4ef218c17928ba573e806ddf8ba5e7ae6d/SiouxFalls).
The PDFs and the 1998 map image were left out.

## Units and conventions

- Free-flow times are in units of 0.01 hours, but they are usually read as minutes.
- OD flows are 100x the paper's Table 1 values (thousands of vehicles per day), so they
  can be read as roughly hourly flows.
- Link cost uses the BPR form `t = t0 * (1 + b * (flow / capacity)^power)`.
- The links are sorted by tail node, so they are not in the order used in the original paper.
- Other published versions of this network have different free-flow times on a few links.
  See `UPSTREAM_README.md`.

## Sources

- LeBlanc, L. J., Morlok, E. K., & Pierskalla, W. P. (1975). An efficient approach to
  solving the road network equilibrium traffic assignment problem.
  *Transportation Research*, 9(5), 309–318.
- Transportation Networks for Research Core Team. *Transportation Networks for Research*.
  https://github.com/bstabler/TransportationNetworks (SiouxFalls folder; accessed 2026-12-06).
