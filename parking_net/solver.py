"""Traffic equilibrium solver.

Owner: Solver lead

Reference: Sheffi (1985), section 1.3 (equilibrium), 3.4-3.5 (system optimum),
12.2 (Method of Successive Averages). See the proposal doc's references.
"""

from collections import defaultdict
from dataclasses import dataclass

import networkx as nx

from parking_net.network import edge_time, edge_time_derivative


@dataclass
class SolveResult:
    flows: dict  # (u, v) -> vehicles
    edge_times: dict  # (u, v) -> minutes
    total_time: float  # sum(flow * time)
    mean_trip_time: float
    iterations: int
    gap: float
    converged: bool = False  # False if max_iter was reached before gap < tol
    drive_share: float | None = None


def _edge_cost(edge, flow, mode, price_min=0.0):
    """Cost traveller sees on one edge: own time (UE) or marginal cost (SO)

    UE: own time + parking price. SO: marginal time cost; prices are money
    transfers, not lost time, so actual social optimum ignores.
    """
    t = edge_time(edge, flow)
    if mode == "ue":
        return t + price_min
    if mode == "so":
        return t + flow * edge_time_derivative(edge, flow)
    raise ValueError(f"unknown mode {mode!r}, expected 'ue' or 'so'")


def _group_by_origin(demand):
    """{origin: [(dest, trips), ...]} so Dijkstra runs once per origin."""
    by_origin = defaultdict(list)
    for origin, dest, trips in demand:
        by_origin[origin].append((dest, trips))
    return by_origin


def _weight(costs):
    """Dijkstra weight func that reads edge costs from 'costs'."""
    return lambda u, v, _data: costs[(u, v)]


def _drive_share(G, flows, total_trips):
    """Share of trips that don't take an alt edge. None if no alt edges exist.

    Assumes each non-driving trip uses exactly one alt edge
    (CSULB: ENT_* -> TRANSIT is alt, TRANSIT -> building is walk).
    """
    alt = [(u, v) for u, v, t in G.edges(data="type") if t == "alt"]
    if not alt or not total_trips:
        return None

    return 1.0 - sum(flows[e] for e in alt) / total_trips


def _costs(G, flows, mode, price_min=None):
    """{(u,v): cost} at the given flows for Dijkstra and the gap."""
    price_min = price_min or {}
    return {
        (u, v): _edge_cost(data, flows[(u, v)], mode, price_min.get((u, v), 0.0))
        for u, v, data in G.edges(data=True)
    }


def _all_or_nothing(G, demand, costs):
    """Put every trip on its curr shortest path. Returns target flows y."""
    y = {e: 0.0 for e in G.edges}

    by_origin = _group_by_origin(demand)
    weight = _weight(costs)
    for o, dests in by_origin.items():
        _, paths = nx.single_source_dijkstra(G, o, weight=weight)
        for d, trips in dests:
            if d not in paths:
                raise nx.NetworkXNoPath(f"no path from {o!r} to {d!r} (closed lot?)")
            path = paths[d]  # list of nodes, e.g. ["A", "C", ...]
            for u, v in zip(path, path[1:]):
                y[(u, v)] += trips
    return y


def _edge_price_minutes(G, prices, value_of_time):
    """{(u, v): price in minutes} for every edge; 0 where no price applies."""
    price_min = {e: 0.0 for e in G.edges}
    if not prices:  # None or {} -> no price_min
        return price_min
    if value_of_time <= 0:
        raise ValueError(f"value_of_time must be > 0, got {value_of_time!r}")

    groups = {data.get("price_group") for _, _, data in G.edges(data=True)}
    unknown = set(prices) - groups
    if unknown:
        raise ValueError(
            f"unknown price group(s) {sorted(unknown)}; network has {sorted(g for g in groups if g)}"
        )

    for u, v, data in G.edges(data=True):
        group = data.get("price_group")
        if group in prices:
            price_min[(u, v)] = prices[group] / value_of_time
    return price_min


def solve(
    G, demand, mode="ue", prices=None, value_of_time=0.25, max_iter=2000, tol=1e-3
):
    """Find the user equilibrium (mode="ue") or social optimum (mode="so").
    Method of Successive Averages (MSA) implementation.

    Args:
        G, demand: from network.load_network
        mode: "ue" uses each edge's own cost; "so" uses marginal cost
        prices: parking price per lot group in dollars.
        value_of_time: dollars per minute, to turn prices into minutes.
        max_iter: MSA iteration cap. Check result.converged
        tol: stop when relative gap < tol. 1e-3 keeps MTT within ~0.05 min on CSULB; looser lets noise hide small effects

    Returns:
        A result object with at least: flow on each edge, time on each edge,
        total travel time, average trip time, share of trips that drive,
        number of iterations, final gap.
    """
    price_min = _edge_price_minutes(G, prices, value_of_time)

    # start with zero flow on every edge
    flows = {e: 0.0 for e in G.edges}
    k, gap = 0, float("inf")

    # send every trip on its curr shortest -> target flows (Dijkstra)
    for k in range(1, max_iter + 1):
        # set each edge weight to curr cost
        costs = _costs(G, flows, mode, price_min)
        target = _all_or_nothing(G, demand, costs)

        # move flows to a step of 1/k -> target
        step = 1.0 / k
        for e in flows:
            flows[e] += step * (target[e] - flows[e])
        # stop when gap < tol
        gap = relative_gap(G, demand, flows, mode, price_min)
        if gap < tol:
            break

    # report with true times, even in 'so' mode
    edge_times = {
        (u, v): edge_time(data, flows[(u, v)]) for u, v, data in G.edges(data=True)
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
        converged=gap < tol,
        drive_share=_drive_share(G, flows, total_trips)
    )


def relative_gap(G, demand, flows, mode="ue", price_min=None):
    """(total cost now - total cost if everyone used a shortest path) / total cost now.

    0 means a perfect equilibrium.
    """
    costs = _costs(G, flows, mode, price_min)

    # what everyone actually spends at these flows
    total_cost = sum(flows[e] * costs[e] for e in G.edges)
    if total_cost == 0:
        return 0.0

    # what everyone spends if every trip took its shortest path at these costs
    by_origin = _group_by_origin(demand)

    # shortest-path cost
    weight = _weight(costs)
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


def marginal_cost_prices(
    G, demand, value_of_time=0.25, so=None, merge=(), **solve_kwargs
):
    """{price_group: dollars} that charge each driver the delay they add to
    others.

    Price per group = flow-weighted mean of x * t'(x) over the group's edges at
    the social optimum, in dollars via value_of_time. Second-best: roads stay
    unpriced and a group shares one price, so the priced UE moves toward the SO
    and lands within ~2% of it at CSULB peak with separate group prices, ~1.5%
    with structure and general sharing one permit price.

    Groups sold under one permit can share a price via `merge`. The shared price
    pools the groups' edges: sum of x * delay / sum of x across all of them,
    not the mean of the separate group prices. At CSULB, structures and general
    lots share the semester permit; the Overflow Lot has its own cheaper permit
    and keeps its own price:
        marginal_cost_prices(G, demand, merge=[{"structure", "general"}])

    Args:
        G, demand: from network.load_network
        value_of_time: dollars per minute
        so: optional SolveResult from solve(mode="so") to skip re-solving
        merge: sets of price groups that share one price; groups not listed
            keep their own. Each group may appear in at most one set.
        **solve_kwargs: passed to solve when so is None (max_iter, tol)

    Returns:
        {price_group: dollars per trip} for every price group in G; 0.0 if the
        group carries no flow at the optimum, {} if G has no price groups.
        Same shape as solve's `prices`, so pass it straight back in:
            solve(G, demand, prices=marginal_cost_prices(G, demand)).

    Raises:
        ValueError: value_of_time <= 0; a merge set is empty, names a group
            not in G, or shares a group with another set.
    """
    if value_of_time <= 0:
        raise ValueError(f"value_of_time must be > 0, got {value_of_time!r}")

    # check merge before solving
    merge = [set(s) for s in merge]
    groups = {d.get("price_group") for _, _, d in G.edges(data=True)} - {None, ""}
    seen = set()
    for s in merge:
        if not s:
            raise ValueError("empty set in merge")
        unknown = s - groups
        if unknown:
            raise ValueError(f"unknown price group(s) in merge: {sorted(unknown)}")
        dup = s & seen
        if dup:
            raise ValueError(f"group(s) in more than one merge set: {sorted(dup)}")
        seen |= s

    if so is None:
        so = solve(G, demand, mode="so", **solve_kwargs)

    weighted = defaultdict(float)
    total = defaultdict(float)

    # per-edge delay (minutes) for priced edges, only at SO flows
    for u, v, data in G.edges(data=True):
        group = data.get("price_group")
        if not group:
            continue
        x = so.flows[(u, v)]
        # minutes added to everyone else on this edge, excluding driver
        delay = x * edge_time_derivative(data, x)

        weighted[group] += x * delay
        total[group] += x

    minutes = {
        g: weighted[g] / total[g] if total[g] > 0 else 0.0
        for g in total
    }
    # shared permit: one flow-weighted price across each merged set
    for merged in merge:
        pooled_delay = sum(weighted[g] for g in merged)
        pooled_flow = sum(total[g] for g in merged)
        shared = pooled_delay / pooled_flow if pooled_flow > 0 else 0.0
        for g in merged:
            minutes[g] = shared

    return {g: m * value_of_time for g, m in minutes.items()}
