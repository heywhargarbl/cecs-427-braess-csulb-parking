"""Traffic equilibrium solver.

Owner: Solver lead

Reference: Sheffi (1985), section 1.3 (equilibrium), 3.4-3.5 (system optimum),
12.2 (Method of Successive Averages). See the proposal doc's references.
"""

from collections import defaultdict
from dataclasses import dataclass

import networkx as nx


@dataclass
class SolveResult:
    flows: dict  # (u, v) -> vehicles
    edge_times: dict  # (u, v) -> minutes
    total_time: float  # sum(flow * time)
    mean_trip_time: float
    iterations: int
    gap: float
    drive_share: float | None = None # TODO: set once alt edges exists (Pricing page will need it)


# temporary until network.py has edge cost implemented
def _edge_time(edge, flow):
    return edge["t0"] + edge["a"] * flow


def _edge_time_derivative(edge, flow):
    return edge["a"]  # flow unused for linear; kept for BPR same function sig


def _edge_cost(edge, flow, mode):
    """Cost traveller sees on one edge: own time (UE) or marginal cost (SO)"""
    # TODO: add price/value_of_time to parking_edges
    t = _edge_time(edge, flow)
    if mode == "ue":
        return t
    if mode == "so":
        return t + flow * _edge_time_derivative(edge, flow)
    raise ValueError(f"unknown mode {mode!r}, expected 'ue' or 'so'")


def _all_or_nothing(G, demand, costs):
    """Put every trip on its curr shortest path. Returns target flows y."""
    y = {e: 0.0 for e in G.edges}

    by_origin = defaultdict(list)
    # get tuple from demand, key: origin, vals: (dest, trips)
    for o, d, trips in demand:
        by_origin[o].append((d, trips))

    weight = lambda u, v, _data: costs[(u, v)]
    for o, dests in by_origin.items():
        _, paths = nx.single_source_dijkstra(G, o, weight=weight)
        for d, trips in dests:
            if d not in paths:
                raise nx.NetworkXNoPath(f"no path from {o!r} to {d!r} (closed lot?)")
            path = paths[d]  # list of nodes, e.g. ["A", "C", ...]
            for u, v in zip(path, path[1:]):
                y[(u, v)] += trips
    return y


def solve(
    G, demand, mode="ue", prices=None, value_of_time=0.25, max_iter=1000, tol=1e-4
):
    """Find the user equilibrium (mode="ue") or social optimum (mode="so").
    Method of Successive Averages (MSA) implementation.

    Args:
        G, demand: from network.load_network
        mode: "ue" uses each edge's own cost; "so" uses marginal cost
        prices: parking price per lot group in dollars. NOT USED YET (see TODO in _edge_cost); passing it has no effect
        value_of_time: dollars per minute, to turn prices into minutes. NOT USED YET

    Returns:
        A result object with at least: flow on each edge, time on each edge,
        total travel time, average trip time, share of trips that drive,
        number of iterations, final gap.
    """
    # start with zero flow on every edge
    flows = {e: 0.0 for e in G.edges}
    k, gap = 0, float("inf")

    # send every trip on its curr shortest -> target flows (Dijkstra)
    for k in range(1, max_iter + 1):
        # set each edge weight to curr cost
        costs = {
            (u, v): _edge_cost(data, flows[(u, v)], mode)
            for u, v, data in G.edges(data=True)
        }
        target = _all_or_nothing(G, demand, costs)

        # move flows to a step of 1/k -> target
        step = 1.0 / k
        for e in flows:
            flows[e] += step * (target[e] - flows[e])
        # stop when gap < tol
        gap = relative_gap(G, demand, flows, mode)
        if gap < tol:
            break

    # report with true times, even in 'so' mode
    edge_times = {
        (u, v): _edge_time(data, flows[(u, v)])
        for u, v, data in G.edges(data=True)
    }
    total_time = sum(flows[e] * edge_times[e] for e in G.edges)
    total_trips = sum(trips for _, _, trips in demand)
    mean_trip_time = total_time / total_trips if total_trips else 0.0

    return SolveResult(
        flows=flows,
        edge_times=edge_times,
        total_time=total_time,
        mean_trip_time=mean_trip_time,
        iterations=k,
        gap=gap,
    )


def relative_gap(G, demand, flows, mode="ue"):
    """(total cost now - total cost if everyone used a shortest path) / total cost now.

    0 means a perfect equilibrium.
    """
    costs = {
        (u, v): _edge_cost(data, flows[(u, v)], mode)
        for u, v, data in G.edges(data=True)
    }

    # what everyone actually spends at these flows
    total_cost = sum(flows[e] * costs[e] for e in G.edges)
    if total_cost == 0:
        return 0.0

    # what everyone spends if every trip took its shortest path at these costs
    # group demand by origin
    by_origin = defaultdict(list)
    for o, d, trips in demand:
        by_origin[o].append((d, trips))

    # shortest-path cost
    weight = lambda u, v, _data: costs[(u, v)]
    shortest_cost = 0.0
    for o, dests in by_origin.items():
        dist = nx.single_source_dijkstra_path_length(G, o, weight=weight)
        for d, trips in dests:
            if d not in dist:
                raise nx.NetworkXNoPath(f"no path from {o!r} to {d!r} (closed lot?)")
            shortest_cost += trips * dist[d]

    return (total_cost - shortest_cost) / total_cost


def price_of_anarchy(G, demand, **kwargs):
    """Total time at equilibrium divided by total time at the social optimum.

    1.0 means selfish routing costs nothing extra; higher is worse.
    """
    kwargs.pop("mode", None)  # mode is set here, not by caller
    ue = solve(G, demand, mode="ue", **kwargs)
    so = solve(G, demand, mode="so", **kwargs)
    if so.total_time == 0:
        return 1.0
    return ue.total_time / so.total_time
