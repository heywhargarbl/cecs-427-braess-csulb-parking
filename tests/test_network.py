"""Network loading and cost function tests. Owner: Campus network role

TODO: loading data/braess gives the expected nodes and edges
TODO: scenario edges only appear when enabled
TODO: closing a lot removes its search edge
"""

import pytest

from parking_net.network import edge_time, edge_time_derivative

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
