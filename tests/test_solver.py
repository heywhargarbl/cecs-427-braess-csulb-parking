"""Solver tests. Owner: Validation role (with Solver lead)

Write tests whose answers can be worked out by hand. Suggested cases:

TODO: social optimum and price of anarchy on the Braess example
TODO: a tiny drive-or-alternative network -> driving cost should settle at the
      alternative's cost
TODO: relative gap is near zero at the solution
"""

import networkx as nx
from networkx.exception import NetworkXNoPath
import pytest

from parking_net.solver import price_of_anarchy, relative_gap, solve


def _make_braess(
    shortcut: bool = False,
) -> tuple[nx.DiGraph, list[tuple[str, str, int]]]:
    """Generates 4-node textbook Braess example Temporary until load_network is implemented.

    Args:
        shortcut (bool): include the C->D shortcut edge
    Returns:
        tuple: (G, demand) where G is a DiGraph with edge attr type, t0, and
        a; demand is a list of (origin, destination, trips)
    """
    G = nx.DiGraph()
    G.add_edge("A", "C", type="linear", t0=0, a=0.01)
    G.add_edge("C", "B", type="linear", t0=45, a=0)
    G.add_edge("A", "D", type="linear", t0=45, a=0)
    G.add_edge("D", "B", type="linear", t0=0, a=0.01)
    if shortcut:
        G.add_edge("C", "D", type="linear", t0=0, a=0)
    demand = [("A", "B", 4000)]

    return G, demand


@pytest.fixture
def braess():
    return _make_braess()


@pytest.fixture
def braess_shortcut():
    return _make_braess(shortcut=True)


def test_braess_no_shortcut(braess):
    # mean_trip_time ~ 65, 2000 vehicles each path
    G, demand = braess

    result = solve(G, demand)

    # approx, within tol in case of fp err
    assert result.mean_trip_time == pytest.approx(65.0, abs=0.1)
    assert result.flows[("A", "C")] == pytest.approx(2000, abs=10)
    assert result.flows[("A", "D")] == pytest.approx(2000, abs=10)


def test_braess_with_shortcut(braess_shortcut):
    # mean_trip_time ~ 80, all 4000 on A->C->D->B
    G, demand = braess_shortcut

    result = solve(G, demand)

    assert result.mean_trip_time == pytest.approx(80.0, abs=0.1)
    for edge in [("A", "C"), ("C", "D"), ("D", "B")]:
        assert result.flows[edge] == pytest.approx(4000, rel=1e-2)
    for edge in [("A", "D"), ("C", "B")]:
        assert result.flows[edge] == pytest.approx(0, abs=40)


def test_relative_gap_values(braess):
    # test relative gap
    G, demand = braess
    equilibrium_flows = {
        ("A", "C"): 2000,
        ("C", "B"): 2000,
        ("A", "D"): 2000,
        ("D", "B"): 2000,
    }
    unbalanced_flows = {
        ("A", "C"): 3000,
        ("C", "B"): 3000,
        ("A", "D"): 1000,
        ("D", "B"): 1000,
    }

    assert relative_gap(G, demand, equilibrium_flows) == pytest.approx(0)
    assert relative_gap(G, demand, unbalanced_flows) == pytest.approx(
        60_000 / 280_000
    )


def test_social_optimum_with_shortcut(braess_shortcut):
    # social optimum with shortcut
    G, demand = braess_shortcut

    result = solve(G, demand, mode="so")

    assert result.mean_trip_time == pytest.approx(64.6875, abs=0.1)
    assert result.flows[("C", "D")] == pytest.approx(500, abs=50)
    assert result.flows[("A", "C")] == pytest.approx(2250, abs=50)
    assert result.flows[("D", "B")] == pytest.approx(2250, abs=50)
    assert result.flows[("A", "D")] == pytest.approx(1750, abs=50)
    assert result.flows[("C", "B")] == pytest.approx(1750, abs=50)


def test_price_of_anarchy_with_shortcut(braess_shortcut):
    G, demand = braess_shortcut

    assert price_of_anarchy(G, demand) == pytest.approx(80 / 64.687, rel=1e-2)


def test_price_of_anarchy_without_shortcut(braess):
    G, demand = braess

    assert price_of_anarchy(G, demand) == pytest.approx(1.0, rel=1e-2)


def test_unreachable_dest_raises():
    G = nx.DiGraph()
    G.add_edge("A", "B", type="linear", t0=1, a=0)
    G.add_node("Z")
    with pytest.raises(nx.NetworkXNoPath, match="'A' to 'Z'"):
        solve(G, [("A", "Z", 10)])


def test_drive_or_alternative_settles_at_alt_cost():
    # drive: A->P costs 10 + 0.01x, P->B free; alternative: A->B flat 40
    # equilibrium: 10 + 0.01x = 40 -> x = 3000 drive, 2000 alternative
    G = nx.DiGraph()
    G.add_edge("A", "P", type="linear", t0=10, a=0.01)
    G.add_edge("P", "B", type="linear", t0=0, a=0)
    G.add_edge("A", "B", type="linear", t0=40, a=0)  # alternative
    demand = [("A", "B", 5000)]

    result = solve(G, demand)

    assert result.edge_times[("A", "P")] == pytest.approx(40, abs=0.1)
    assert result.flows[("A", "P")] == pytest.approx(3000, abs=10)
    assert result.flows[("A", "B")] == pytest.approx(2000, abs=10)
    assert result.mean_trip_time == pytest.approx(40, abs=0.1)


def test_converged_true_at_solution(braess):
    G, demand = braess

    assert solve(G, demand).converged


def test_converged_false_when_max_iter_hit(braess_shortcut):
    G, demand = braess_shortcut

    result = solve(G, demand, mode="so", max_iter=2)

    assert result.iterations == 2
    assert not result.converged
