from pathlib import Path

import pytest

from parking_net.network import load_network
from parking_net.scenarios import (
    PRESETS,
    list_scenarios,
    pass_price_per_trip,
    scale_demand,
)

DATA = Path(__file__).resolve().parents[1] / "data"


def test_scale_demand_multiplies_trips():
    demand = [("A", "B", 100), ("A", "C", 50.0)]

    assert scale_demand(demand, 1.5) == [("A", "B", 150.0), ("A", "C", 75.0)]


def test_scale_demand_does_not_modify_input():
    demand = [("A", "B", 100)]

    scale_demand(demand, 2)

    assert demand == [("A", "B", 100)]


def test_scale_demand_zero_and_identity():
    demand = [("A", "B", 100)]

    assert scale_demand(demand, 0) == [("A", "B", 0)]
    assert scale_demand(demand, 1) == demand
    assert scale_demand([], 3) == []


def test_scale_demand_negative_factor_raises():
    with pytest.raises(ValueError, match="factor"):
        scale_demand([("A", "B", 100)], -0.1)


def test_list_scenarios_braess():
    assert list_scenarios(DATA / "braess") == ["shortcut"]


def test_list_scenarios_csulb():
    assert list_scenarios(DATA / "csulb") == ["connector", "overflow"]


def test_list_scenarios_none_in_dataset(tmp_path):
    (tmp_path / "edges.csv").write_text(
        "source,target,type,t0,capacity,a,b,lot,price_group,scenario\n"
        "A,B,linear,1,,0,,,,\n"
    )

    assert list_scenarios(tmp_path) == []


def test_list_scenarios_keeps_names_pandas_reads_as_missing(tmp_path):
    # load_network reads these as plain text, so they must be listed too
    (tmp_path / "edges.csv").write_text(
        "source,target,type,t0,capacity,a,b,lot,price_group,scenario\n"
        "A,B,linear,1,,0,,,,NA\n"
        "B,C,linear,1,,0,,,,null\n"
        "C,D,linear,1,,0,,,,\n"
    )

    assert list_scenarios(tmp_path) == ["NA", "null"]


def test_peak_overflow_price_is_the_permit_spread_over_the_semester():
    assert PRESETS["peak"]["prices"]["overflow"] == 2.5


def test_list_scenarios_no_scenario_column(tmp_path):
    (tmp_path / "edges.csv").write_text("source,target,type,t0\nA,B,linear,1\n")

    assert list_scenarios(tmp_path) == []


def test_list_scenarios_missing_folder_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        list_scenarios(tmp_path / "nope")


def test_presets_have_required_keys():
    assert {"peak", "normal"} <= set(PRESETS)
    for preset in PRESETS.values():
        assert {"label", "demand_factor", "scenarios", "prices"} <= set(preset)
        assert preset["demand_factor"] > 0


def test_preset_scenarios_exist_in_csulb():
    available = set(list_scenarios(DATA / "csulb"))

    for preset in PRESETS.values():
        assert set(preset["scenarios"]) <= available


def test_peak_opens_overflow_normal_does_not():
    assert "overflow" in PRESETS["peak"]["scenarios"]
    assert "overflow" not in PRESETS["normal"]["scenarios"]
    assert PRESETS["normal"]["demand_factor"] < PRESETS["peak"]["demand_factor"]


@pytest.mark.parametrize("name", ["peak", "normal"])
def test_presets_load_and_scale_csulb(name):
    preset = PRESETS[name]

    G, demand = load_network(DATA / "csulb", scenarios=preset["scenarios"])
    scaled = scale_demand(demand, preset["demand_factor"])

    total = sum(t for _, _, t in demand)
    assert sum(t for _, _, t in scaled) == pytest.approx(total * preset["demand_factor"])
    # the road to the Overflow Lot only exists when the scenario is on
    assert (("ENT_7TH", "OVF_in") in G.edges) == ("overflow" in preset["scenarios"])


def test_pass_price_per_trip():
    # $259 and $150 both buy 15 weeks x 4 days = 60 trips
    assert pass_price_per_trip(259, 15) == 4.32
    assert pass_price_per_trip(150, 15) == 2.5
    assert pass_price_per_trip(100, 5, days_per_week=5) == 4.0


def test_preset_prices_use_csulb_price_groups():
    G, _ = load_network(DATA / "csulb", scenarios=["overflow"])
    groups = {d["price_group"] for _, _, d in G.edges(data=True)} - {None}

    for preset in PRESETS.values():
        assert set(preset["prices"]) == groups
