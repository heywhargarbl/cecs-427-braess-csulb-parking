"""Analysis tests. Owner: Validation role"""
import pytest
from parking_net.analysis import (
    SETTINGS,
    braess_check,
    conclusions,
    price_sweep,
    sensitivity,
)


def test_braess_check():
    results = braess_check("data/braess", "shortcut")

    assert results.iloc[0]["mean_trip_time"] == pytest.approx(65)
    assert results.iloc[1]["mean_trip_time"] == pytest.approx(80)
    assert results["converged"].all()


def test_price_sweep():
    results = price_sweep("data/csulb", [0, 4, 8])

    assert results["drive_share"].is_monotonic_decreasing
    assert results["drive_share"].iloc[0] > results["drive_share"].iloc[-1]
    assert results["converged"].all()


def test_value_of_time():
    results = sensitivity("data/csulb")

    time_results = results[
        results["experiment"] == "value_of_time"
    ]

    assert time_results["drive_share"].nunique() > 1
    assert time_results["converged"].all()


@pytest.fixture(scope="module")
def conclusions_table():
    return conclusions()


def test_conclusions_has_base_case_and_each_setting(conclusions_table):
    assert len(conclusions_table) == 1 + sum(len(v) for _, v in SETTINGS)
    assert conclusions_table["setting"].isna().iloc[0]
    assert conclusions_table["converged"].all()


def test_conclusions_base_case(conclusions_table):
    base = conclusions_table.iloc[0]

    assert base["connector"] == pytest.approx(1.47, abs=0.02)
    assert base["gap_none"] == pytest.approx(34.7, abs=0.2)
    assert base["gap_priced"] == pytest.approx(1.4, abs=0.1)
    assert round(base["share_priced"]) == 63


def test_conclusions_skip_connector_for_value_of_time(conclusions_table):
    vot = conclusions_table[conclusions_table["setting"] == "vot"]
    others = conclusions_table[conclusions_table["setting"] != "vot"]

    assert vot["connector"].isna().all()
    assert others["connector"].notna().all()
