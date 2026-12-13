"""Solver tests. Owner: Validation role (with Solver lead)

Write tests whose answers can be worked out by hand.
"""

import networkx as nx
import pytest

from parking_net.solver import (
    _edge_price_minutes,
    marginal_cost_prices,
    price_of_anarchy,
    relative_gap,
    solve,
)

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


@pytest.fixture
def priced():
    """Drive O = origin, P = parking, D = destination.

    Drive O->P->D (O->P priced, group 'lot') or take alt O-D, flat 30 min.
    Hand worked UE: no price -> 10 + 0.01x = 30 -> 2000 of 3000 drive
    """
    G = nx.DiGraph()
    G.add_edge("O", "P", type="linear", t0=10, a=0.01, price_group="lot")
    G.add_edge("P", "D", type="walk", t0=0, price_group=None)  # blank in csv
    G.add_edge("O", "D", type="alt", t0=30)  # no price_group key
    return G, [("O", "D", 3000)]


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
    assert relative_gap(G, demand, unbalanced_flows) == pytest.approx(60_000 / 280_000)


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


def test_edge_price_minutes_no_prices_is_all_zero(priced):
    G, _ = priced
    for prices in (None, {}):
        assert _edge_price_minutes(G, prices, 0.25) == {e: 0.0 for e in G.edges}


def test_edge_price_minutes_converts_dollar_to_minutes(priced):
    G, _ = priced
    # $2 / $0.25 per min = 8 min, only on the 'lot' edge
    assert _edge_price_minutes(G, {"lot": 2}, 0.25) == {
        ("O", "P"): 8.0,
        ("P", "D"): 0.0,
        ("O", "D"): 0.0,
    }


def test_edge_price_minutes_unknown_group_raises(priced):
    G, _ = priced
    with pytest.raises(ValueError, match="nope"):
        _edge_price_minutes(G, {"nope": 1}, 0.25)


@pytest.mark.parametrize("vot", [0, -0.25])
def test_edge_price_minutes_bad_value_of_time_raises(priced, vot):
    G, _ = priced
    with pytest.raises(ValueError, match="value_of_time"):
        _edge_price_minutes(G, {"lot": 2}, vot)


def test_price_lowers_driving(priced):
    G, demand = priced
    # $2 at $0.25/min = 8 min: 18 + 0.01x = 30 -> x = 1200 drive
    free = solve(G, demand)
    paid = solve(G, demand, prices={"lot": 2})

    assert free.flows[("O", "P")] == pytest.approx(2000, rel=1e-2)
    assert paid.flows[("O", "P")] == pytest.approx(1200, rel=1e-2)
    assert paid.converged  # fails if relative_gap ignores prices


def test_reported_times_exclude_prices(priced):
    G, demand = priced
    paid = solve(G, demand, prices={"lot": 2})

    # time on O->P is 10 + 0.01 * 1200 = 22, not 30
    assert paid.edge_times[("O", "P")] == pytest.approx(22, rel=1e-2)


def test_so_ignores_prices(priced):
    G, demand = priced
    a = solve(G, demand, mode="so")
    b = solve(G, demand, mode="so", prices={"lot": 2})

    assert a.flows == pytest.approx(b.flows)


def test_drive_share_from_alt_flow(priced):
    G, demand = priced
    free = solve(G, demand)
    paid = solve(G, demand, prices={"lot": 2})

    assert free.drive_share == pytest.approx(2000 / 3000, rel=1e-2)
    assert paid.drive_share == pytest.approx(1200 / 3000, rel=1e-2)


def test_drive_share_none_without_alt_edges(braess):
    G, demand = braess

    assert solve(G, demand).drive_share is None


def test_marginal_cost_price_hand_worked(priced):
    # SO: 10 + 0.02x = 30 -> x = 1000; delay =1000 * 0.01 = 10min -> $2.50
    G, demand = priced

    assert marginal_cost_prices(G, demand) == pytest.approx({"lot": 2.50}, rel=1e-2)


def test_marginal_cost_price_moves_ue_to_optimum(priced):
    # apply price moves equilibrium total time towards optimum
    G, demand = priced
    free = solve(G, demand)
    so = solve(G, demand, mode="so")
    paid = solve(G, demand, prices=marginal_cost_prices(G, demand, so=so))

    assert paid.total_time < free.total_time
    assert paid.total_time == pytest.approx(so.total_time, rel=1e-2)  # 80,000
    assert paid.drive_share == pytest.approx(1 / 3, rel=1e-2)


def test_marginal_cost_price_scales_with_vot(priced):
    G, demand = priced

    assert (
        marginal_cost_prices(G, demand, value_of_time=0.5)["lot"]
        == pytest.approx(5.0, rel=1e-2)
    )


def test_marginal_cost_price_reuses_so(priced):
    G, demand = priced
    so = solve(G, demand, mode="so")

    assert marginal_cost_prices(G, demand, so=so) == marginal_cost_prices(G, demand)


def test_marginal_cost_price_none_without_groups(braess):
    G, demand = braess

    assert marginal_cost_prices(G, demand) == {}


@pytest.mark.parametrize("vot", [0, -1])
def test_marginal_cost_price_bad_vot_raises(priced, vot):
    G, demand = priced
    with pytest.raises(ValueError):
        marginal_cost_prices(G, demand, value_of_time=vot)


def test_marginal_cost_price_is_flow_weighted():
    # two lots in one group, alt is 30 min, 3000 trips
    # SO lot 1: 10 + 0.02x = 30 -> x = 1000, delay = 1000 * 0.01 = 10 min
    # SO lot 2: 14 + 0.04x = 30 -> x = 400, delay = 400 * 0.02 = 8 min
    # weighted (1000*10 + 400*8) / 1400 = 9.4286 min -> $2.357 (plain mean = $2.25)
    G = nx.DiGraph()
    G.add_edge("O", "P1", type="linear", t0=10, a=0.01, price_group="g")
    G.add_edge("O", "P2", type="linear", t0=14, a=0.02, price_group="g")
    G.add_edge("P1", "D", type="walk", t0=0)
    G.add_edge("P2", "D", type="walk", t0=0)
    G.add_edge("O", "D", type="alt", t0=30)
    demand = [("O", "D", 3000)]

    assert (
        marginal_cost_prices(G, demand)["g"]
        == pytest.approx(13200 / 1400 * 0.25, rel=1e-2)
    )


@pytest.fixture
def three_groups():
    """Three parallel routes O->D, one price group each, no alt (everyone drives).

    SO: 10 + 0.02x1 = 20 + 0.02x2 = 30 + 0.02x3 = lam, x1 + x2 + x3 = 3000
    -> lam = 40, x = 1500 / 1000 / 500, delay a*x = 15 / 10 / 5 min
    -> at $0.25/min: structure $3.75, general $2.50, overflow $1.25
    """
    G = nx.DiGraph()
    G.add_edge("O", "S", type="linear", t0=10, a=0.01, price_group="structure")
    G.add_edge("O", "G", type="linear", t0=20, a=0.01, price_group="general")
    G.add_edge("O", "V", type="linear", t0=30, a=0.01, price_group="overflow")
    for lot in ("S", "G", "V"):
        G.add_edge(lot, "D", type="walk", t0=0)
    demand = [("O", "D", 3000)]
    return G, demand


def test_merge_default_is_separate_prices(three_groups):
    G, demand = three_groups

    assert marginal_cost_prices(G, demand) == pytest.approx(
        {"structure": 3.75, "general": 2.50, "overflow": 1.25}, rel=1e-2
    )


def test_merge_is_flow_weighted(three_groups):
    # (1500*15 + 1000*10) / 2500 = 13 min -> $3.25 (plain mean of prices = $3.125)
    G, demand = three_groups
    prices = marginal_cost_prices(G, demand, merge=[{"structure", "general"}])

    assert prices["structure"] == pytest.approx(3.25, rel=1e-2)
    assert prices["general"] == prices["structure"]


def test_merge_lies_between_group_prices(three_groups):
    G, demand = three_groups
    so = solve(G, demand, mode="so")
    separate = marginal_cost_prices(G, demand, so=so)
    merged = marginal_cost_prices(G, demand, so=so, merge =[{"structure", "general"}])

    assert merged["overflow"] == separate["overflow"]
    assert merged.keys() == separate.keys()
    assert separate["general"] < merged["structure"]
    assert merged["general"] == merged["structure"]


@pytest.mark.parametrize(
    "merge",
    [
        [{"structure", "nope"}],  # unknown group
        [{"structure", "general"}, {"general", "overflow"}],  # group in two sets
        [set()],  # empty set
    ],
)
def test_merge_bad_input_raises(three_groups, merge):
    G, demand = three_groups

    with pytest.raises(ValueError):
        marginal_cost_prices(G, demand, merge=merge)
