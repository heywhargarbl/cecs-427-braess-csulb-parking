"""Build the network graph from CSV files and define edge cost functions.

Owner: Campus network role (with Solver lead for cost functions)

Design notes (see the proposal doc, "Network model"):
- Directed graph (networkx.DiGraph).
- Every part of a commute is an edge: road, search (inside a lot), walk, shuttle,
  and an alternative edge for not driving (bus, carpool, bike).
- Each lot is two nodes, <LOT>_in and <LOT>_park, joined by its search edge.
- Some edges only exist in a named scenario (e.g. a new connector road).
"""
import math
from pathlib import Path

import networkx as nx
import pandas as pd

BPR_TYPES = {"road", "search"}
CONSTANT_TYPES = {"walk", "shuttle", "alt"}

# team defaults for blank a / b (see data/README.md)
DEFAULT_CURVE = {
    "road": {"a": 0.15, "b": 4},  # standard BPR
    "search": {"a": 19, "b": 4},  # 1.5 min empty -> 30 min at capacity when t0 = 1.5
}

NUMERIC_EDGE_COLS = ("t0", "capacity", "a", "b")
TEXT_EDGE_COLS = ("lot", "price_group", "scenario")


def _blank_to_none(value):
    """pandas reads blank cells as NaN; store them as None instead."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, str) and value.strip() == "":
        return None
    return value

def _bpr_params(edge):
    t0, a, b, c = edge["t0"], edge["a"], edge["b"], edge["capacity"]
    if c is None or math.isnan(c) or c <= 0:
        raise ValueError(f"{edge['type']} edge needs capacity > 0, got capacity={c!r}")
    if b is None or math.isnan(b) or b < 1:
        raise ValueError(f"{edge['type']} edge needs b >= 1, got b={b!r}")
    return t0, a, b, c


def load_network(folder, scenarios=(), closed_lots=()):
    """Read nodes.csv, edges.csv, demand.csv from `folder` and build the graph.

    Args:
        folder: path to a dataset folder (see data/README.md for the CSV format).
        scenarios: names of optional edges to include.
        closed_lots: lot ids whose search edges should be left out.

    Returns:
        (G, demand) where G is a DiGraph and demand is a list of
        (origin, destination, trips).

    Node attributes: type, label, x, y.
    Edge attributes: type, t0, capacity, a, b, lot, price_group, scenario
    (blank cells become None; blank a / b on road and search edges get the
    team defaults in DEFAULT_CURVE).

    Raises ValueError for a scenario or lot name the dataset doesn't have
    (catches typos), and for edges or demand that name unknown nodes.
    """
    folder = Path(folder)
    # read ids and text as strings so ids like "1" or "NA" stay as written
    text = {"keep_default_na": False, "na_values": [""]}
    nodes = pd.read_csv(folder / "nodes.csv", dtype={"id": str, "type": str, "label": str}, **text)
    edges = pd.read_csv(
        folder / "edges.csv",
        dtype={"source": str, "target": str, "type": str, **{c: str for c in TEXT_EDGE_COLS}},
        **text,
    )
    demand_df = pd.read_csv(folder / "demand.csv", dtype={"origin": str, "destination": str}, **text)

    scenarios, closed_lots = set(scenarios), set(closed_lots)
    known_scenarios = {s for s in edges["scenario"].dropna()}
    known_lots = {lot for lot in edges["lot"].dropna()}
    if scenarios - known_scenarios:
        raise ValueError(
            f"unknown scenario(s) {sorted(scenarios - known_scenarios)} in {folder}; "
            f"available: {sorted(known_scenarios)}"
        )
    if closed_lots - known_lots:
        raise ValueError(
            f"unknown lot(s) {sorted(closed_lots - known_lots)} in {folder}; "
            f"available: {sorted(known_lots)}"
        )

    G = nx.DiGraph()
    for row in nodes.itertuples(index=False):
        G.add_node(
            row.id,
            type=row.type,
            label=_blank_to_none(row.label) or row.id,
            x=float(row.x),
            y=float(row.y),
        )

    for row in edges.to_dict("records"):
        u, v = row["source"], row["target"]
        for end in (u, v):
            if end not in G:
                raise ValueError(f"edge {u}->{v} uses node {end!r} not in nodes.csv")

        attrs = {"type": row["type"]}
        for col in NUMERIC_EDGE_COLS:
            val = _blank_to_none(row[col])
            attrs[col] = None if val is None else float(val)
        for col in TEXT_EDGE_COLS:
            attrs[col] = _blank_to_none(row[col])
        for param, default in DEFAULT_CURVE.get(attrs["type"], {}).items():
            if attrs[param] is None:
                attrs[param] = default

        if attrs["scenario"] is not None and attrs["scenario"] not in scenarios:
            continue
        if attrs["type"] == "search" and attrs["lot"] in closed_lots:
            continue
        if G.has_edge(u, v):
            raise ValueError(f"duplicate edge {u}->{v} (DiGraph holds one edge per pair)")
        G.add_edge(u, v, **attrs)

    demand = []
    for row in demand_df.itertuples(index=False):
        for end in (row.origin, row.destination):
            if end not in G:
                raise ValueError(f"demand row uses node {end!r} not in nodes.csv")
        trips = float(row.trips)
        if trips > 0:
            demand.append((row.origin, row.destination, trips))

    return G, demand


def edge_time(edge: dict, flow: float) -> float:
    """Travel time in minutes on one edge carrying `flow` users."""
    t = edge["type"]
    if t == "linear":
        # t(flow) = t0 + a * flow
        return edge["t0"] + edge["a"] * flow
    elif t in BPR_TYPES:
        # road/search edges
        t0, a, b, c = _bpr_params(edge)
        return t0 * (1 + a * (flow / c ) ** b)
    elif t in CONSTANT_TYPES:
        # walks, shuttle, alts
        return edge["t0"]
    else:
        raise ValueError(f"unknown edge type {t!r}")


def edge_time_derivative(edge: dict, flow: float) -> float:
    """Derivative of edge_time with respect to flow (needed for the social optimum)."""
    t = edge["type"]
    if t == "linear":
        # t'(flow) = a
        return edge["a"]
    elif t in BPR_TYPES:
        t0, a, b, c = _bpr_params(edge)
        return ((t0 * a * b) / c) * ((flow / c) ** (b - 1))
    elif t in CONSTANT_TYPES:
        return 0.0
    else: raise ValueError(f"unknown edge type {t!r}")
