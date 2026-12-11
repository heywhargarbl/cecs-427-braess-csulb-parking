"""Network loading and cost function tests. Owner: Campus network role"""

from pathlib import Path

import pytest

from parking_net.network import edge_time, edge_time_derivative, load_network
from parking_net.solver import solve

DATA = Path(__file__).resolve().parent.parent / "data"
BRAESS = DATA / "braess"
CSULB = DATA / "csulb"

LINEAR = {"type": "linear", "t0": 0, "a": 0.01}
ROAD = {"type": "road", "t0": 2, "a": 0.15, "b": 4, "capacity": 100}
SEARCH = {"type": "search", "t0": 1.5, "a": 19, "b": 4, "capacity": 100}


@pytest.mark.parametrize("edge", [ROAD, SEARCH], ids=["road", "search"])
@pytest.mark.parametrize("flow", [10, 50, 150])
def test_bpr_derivative_matches_finite_difference(edge, flow):
    h = 1e-4
    fd = (edge_time(edge, flow + h) - edge_time(edge, flow - h)) / (2 * h)
    assert edge_time_derivative(edge, flow) == pytest.approx(fd, rel=1e-5)


def test_linear_time():
    # check t0=0, a=0.01 at 4000 → 40; t0=45, a=0 → 45 at any flow
    assert edge_time(LINEAR, 4000) == pytest.approx(40)

    fixed = {**LINEAR, "t0": 45, "a": 0}

    assert edge_time(fixed, 0) == pytest.approx(45)
    assert edge_time(fixed, 4000) == pytest.approx(45)


def test_search_curve_endpoints():
    # t0=1.5, a=19, b=4, capacity=100 → 1.5 at 0, 30 at 100
    assert edge_time(SEARCH, 0) == pytest.approx(1.5)
    assert edge_time(SEARCH, 100) == pytest.approx(30)


def test_road_at_capacity():
    # a=0.15, b=4 → 1.15 * t0 at capacity
    assert edge_time(ROAD, 100) == pytest.approx(2.3)


@pytest.mark.parametrize("etype", ["walk", "shuttle", "alt"])
@pytest.mark.parametrize("flow", [0, 10_000])
def test_constant_types(etype, flow):
    # walk, shuttle, alt (parametrize): time is t0 at 0 and at a large flow, derivative is 0
    edge = {"type": etype, "t0": 5}
    assert edge_time(edge, flow) == pytest.approx(5)
    assert edge_time_derivative(edge, flow)  == pytest.approx(0)


FUNCS = [edge_time, edge_time_derivative]

@pytest.mark.parametrize("func", FUNCS)
@pytest.mark.parametrize(
    "field, value, match",
    [
        ("capacity", 0, "capacity"),
        ("capacity", None, "capacity"),
        ("capacity", float("nan"), "capacity"),
        ("b", 0.5, "b >= 1"),
        ("b", float("nan"), "b >= 1")
    ],
    ids=["cap-0", "cap-None", "cap-NaN", "b-0.5", "b-NaN"]
)
def test_bad_bpr_params_raise(func, field, value, match):
    # capacity 0, None, NaN; b 0.5, NaN → ValueError from both functions
    with pytest.raises(ValueError, match=match):
        func({**SEARCH, field: value}, 50)

@pytest.mark.parametrize("func", FUNCS)
def test_unknown_type_raises(func):
    # {"type": "bus", ...} → ValueError from both
    with pytest.raises(ValueError, match="unknown edge type"):
        func({"type": "bus", "t0": 1}, 10)


# ---------- load_network ----------


def test_load_braess_nodes_edges_demand():
    G, demand = load_network(BRAESS)

    assert set(G.nodes) == {"A", "B", "C", "D"}
    assert set(G.edges) == {("A", "C"), ("C", "B"), ("A", "D"), ("D", "B")}
    assert demand == [("A", "B", 4000)]
    assert G.nodes["A"] == {"type": "entrance", "label": "A", "x": 0.0, "y": 0.0}
    ac = G.edges["A", "C"]
    assert ac["type"] == "linear"
    assert ac["t0"] == 0 and ac["a"] == pytest.approx(0.01)
    # blank cells become None, not NaN
    assert ac["capacity"] is None and ac["b"] is None
    assert ac["lot"] is None and ac["price_group"] is None and ac["scenario"] is None


def test_scenario_edges_only_when_enabled():
    G, _ = load_network(BRAESS)
    assert not G.has_edge("C", "D")

    G, _ = load_network(BRAESS, scenarios=["shortcut"])
    assert G.has_edge("C", "D")
    assert G.edges["C", "D"]["scenario"] == "shortcut"


def test_unknown_scenario_or_lot_raises():
    with pytest.raises(ValueError, match="unknown scenario"):
        load_network(BRAESS, scenarios=["shortcutt"])
    with pytest.raises(ValueError, match="unknown lot"):
        load_network(BRAESS, closed_lots=["PS9"])


def test_braess_solves_to_textbook_answers():
    assert solve(*load_network(BRAESS)).mean_trip_time == pytest.approx(65, abs=0.1)
    assert solve(*load_network(BRAESS, scenarios=["shortcut"])).mean_trip_time == pytest.approx(80, abs=0.1)


@pytest.fixture
def tiny_lot(tmp_path):
    """One entrance, one road, one lot (search edge with blank a/b), one walk."""
    (tmp_path / "nodes.csv").write_text(
        "id,type,label,x,y\n"
        "E,entrance,Entrance,0,0\n"
        "L_in,lot_entry,Lot,1,0\n"
        "L_park,lot_parked,Lot parked,2,0\n"
        "B,building,Building,3,0\n"
    )
    (tmp_path / "edges.csv").write_text(
        "source,target,type,t0,capacity,a,b,lot,price_group,scenario\n"
        "E,L_in,road,2,1000,,,,,\n"
        "L_in,L_park,search,1.5,100,,,L,general,\n"
        "L_park,B,walk,5,,,,,,\n"
        "E,B,alt,40,,,,,,\n"
    )
    (tmp_path / "demand.csv").write_text("origin,destination,trips\nE,B,50\n")
    return tmp_path


def test_blank_curve_params_get_defaults(tiny_lot):
    G, _ = load_network(tiny_lot)

    road, search = G.edges["E", "L_in"], G.edges["L_in", "L_park"]
    assert (road["a"], road["b"]) == (0.15, 4)
    assert (search["a"], search["b"]) == (19, 4)
    assert search["lot"] == "L" and search["price_group"] == "general"
    # with defaults filled in, the search curve hits 30 min at capacity
    assert edge_time(search, 100) == pytest.approx(30)


def test_closing_a_lot_removes_its_search_edge(tiny_lot):
    G, _ = load_network(tiny_lot, closed_lots=["L"])

    assert not G.has_edge("L_in", "L_park")
    assert G.has_edge("E", "L_in")  # only the search edge goes
    # everyone takes the alternative
    assert solve(G, [("E", "B", 50)]).mean_trip_time == pytest.approx(40)


# ---------- data/csulb sanity checks ----------


def test_csulb_shape():
    G, demand = load_network(CSULB)
    types = {t for _, t in G.nodes(data="type")}

    assert 20 <= G.number_of_nodes() <= 40
    assert types == {"entrance", "intersection", "lot_entry", "lot_parked", "building"}
    assert {t for *_, t in G.edges(data="type")} >= {"road", "search", "walk", "shuttle", "alt"}
    for u, v, data in G.edges(data=True):
        if data["type"] == "search":
            assert data["lot"] and data["price_group"], f"search edge {u}->{v} needs lot and price_group"
            assert (u, v) == (f"{data['lot']}_in", f"{data['lot']}_park")
    assert all(G.nodes[o]["type"] == "entrance" and G.nodes[d]["type"] == "building" for o, d, _ in demand)


def test_csulb_scenarios_add_edges():
    base, _ = load_network(CSULB)
    for name in ("connector", "overflow"):
        G, _ = load_network(CSULB, scenarios=[name])
        assert G.number_of_edges() > base.number_of_edges(), name


@pytest.mark.parametrize("closed", [(), ("PS1",), ("PS1", "PS2", "PS3")])
def test_csulb_every_trip_has_a_route(closed):
    # the alt edge means nobody is stranded, even with lots closed
    G, demand = load_network(CSULB, scenarios=["connector", "overflow"], closed_lots=closed)
    result = solve(G, demand, max_iter=50, tol=1e-2)
    assert result.mean_trip_time > 0
