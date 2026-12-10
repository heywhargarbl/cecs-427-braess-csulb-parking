"""Network drawing tests. Owner: App and visualization role"""

import networkx as nx
import pytest

from parking_net.solver import solve
from parking_net.viz import IDLE_COLOR, draw_network, edge_delay, node_positions


def _braess(shortcut=False, positions=True):
    G = nx.DiGraph()
    for node, x, y in [("A", 0, 1), ("C", 1, 2), ("D", 1, 0), ("B", 2, 1)]:
        G.add_node(node, **({"x": x, "y": y} if positions else {}))
    G.add_edge("A", "C", type="linear", t0=0, a=0.01)
    G.add_edge("C", "B", type="linear", t0=45, a=0)
    G.add_edge("A", "D", type="linear", t0=45, a=0)
    G.add_edge("D", "B", type="linear", t0=0, a=0.01)
    if shortcut:
        G.add_edge("C", "D", type="linear", t0=0, a=0)
    return G, [("A", "B", 4000)]


def _lines(fig, G):
    """{(u, v): line style}; edge traces come first, in edge order."""
    return {edge: trace.line for edge, trace in zip(G.edges, fig.data)}


def test_positions_come_from_nodes():
    G, _ = _braess()
    assert node_positions(G)["C"] == (1.0, 2.0)


@pytest.mark.parametrize("missing", [None, float("nan")])
def test_positions_fall_back_to_layout(missing):
    G, _ = _braess()
    G.nodes["C"]["x"] = missing
    pos = node_positions(G)
    assert set(pos) == set(G.nodes)
    assert pos["A"] != (0.0, 1.0)


def test_delay_ignores_free_flow_time():
    G, demand = _braess()
    delays = edge_delay(G, solve(G, demand))
    assert delays[("A", "C")] == pytest.approx(20, abs=0.1)
    assert delays[("C", "B")] == pytest.approx(0)


def test_width_follows_flow_and_unused_edges_are_dashed():
    G, demand = _braess(shortcut=True)
    lines = _lines(draw_network(G, solve(G, demand)), G)
    assert lines[("A", "C")].width > lines[("A", "D")].width
    assert lines[("A", "D")].dash == "dash"
    assert lines[("A", "D")].color == IDLE_COLOR


def test_shared_scale_makes_figures_comparable():
    G, demand = _braess()
    result = solve(G, demand)
    own_scale = _lines(draw_network(G, result), G)
    shared = _lines(draw_network(G, result, flow_max=4000, delay_max=40), G)
    assert shared[("A", "C")].width < own_scale[("A", "C")].width
    assert shared[("A", "C")].color != own_scale[("A", "C")].color


def test_two_way_road_is_drawn_apart():
    G = nx.DiGraph()
    G.add_node("A", x=0, y=0)
    G.add_node("B", x=1, y=0)
    G.add_edge("A", "B")
    G.add_edge("B", "A")
    fig = draw_network(G)
    assert fig.data[0].y != fig.data[1].y


def test_draws_without_result_or_positions():
    G, _ = _braess(positions=False)
    fig = draw_network(G)
    assert all(line.color == IDLE_COLOR for line in _lines(fig, G).values())
