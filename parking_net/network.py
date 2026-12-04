"""Build the network graph from CSV files and define edge cost functions.

Owner: Campus network role (with Solver lead for cost functions)

Design notes (see the proposal doc, "Network model"):
- Directed graph (networkx.DiGraph).
- Every part of a commute is an edge: road, search (inside a lot), walk, shuttle,
  and an alternative edge for not driving (bus, carpool, bike).
- Each lot is two nodes, <LOT>_in and <LOT>_park, joined by its search edge.
- Some edges only exist in a named scenario (e.g. a new connector road).
"""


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


def edge_time(edge, flow):
    """Travel time in minutes on one edge carrying `flow` users.

    TODO: implement a cost for each edge type, for example
    - road:   BPR curve, t0 * (1 + a * (flow / capacity) ** b)
    - search: same shape, steeper (team estimate: ~1.5 min empty, ~30 min full)
    - linear: t0 + a * flow (textbook examples such as data/braess)
    - walk, shuttle, alternative: constant t0
    """
    raise NotImplementedError


def edge_time_derivative(edge, flow):
    """Derivative of edge_time with respect to flow (needed for the social optimum).

    TODO: derive by hand for each edge type and write it here.
    """
    raise NotImplementedError
