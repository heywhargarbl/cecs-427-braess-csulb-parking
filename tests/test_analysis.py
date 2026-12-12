"""Analysis tests. Owner: Validation role"""
import pytest
from parking_net.analysis import braess_check, price_sweep, sensitivity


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