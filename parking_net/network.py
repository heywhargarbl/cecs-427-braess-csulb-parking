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

BPR_TYPES = {"road", "search"}
CONSTANT_TYPES = {"walk", "shuttle", "alt"}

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

    TODO:
    - read the three CSVs with pandas
    - add nodes with their type, label and drawing position
    - add edges with type, t0, capacity and curve parameters
    - skip scenario edges that are not enabled and closed lots
    """
    raise NotImplementedError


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
