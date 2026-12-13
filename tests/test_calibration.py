"""Calibration tests. Owner: Field data role"""

from pathlib import Path

import numpy as np
import pytest

from parking_net.calibration import (
    fit_by_lot,
    fit_search_curve,
    load_search_times,
    search_time,
)
from parking_net.network import edge_time

DATA = Path(__file__).resolve().parents[1] / "data"
OCC = np.linspace(0.3, 1.1, 30)


@pytest.mark.parametrize("a, b", [(19, 4), (5, 2), (40, 6), (0.15, 4)])
def test_fit_recovers_parameters_from_exact_points(a, b):
    fit = fit_search_curve(OCC, search_time(OCC, 1.5, a, b))

    assert fit.a == pytest.approx(a, rel=1e-3)
    assert fit.b == pytest.approx(b, rel=1e-3)
    assert fit.rmse_log == pytest.approx(0, abs=1e-6)
    assert fit.n == len(OCC)


def test_fit_recovers_parameters_from_noisy_points():
    rng = np.random.default_rng(427)
    occ = rng.uniform(0.4, 1.05, 200)
    minutes = search_time(occ, 1.5, 19, 4) * np.exp(rng.normal(0, 0.2, occ.size))

    fit = fit_search_curve(occ, minutes)

    assert fit.a == pytest.approx(19, rel=0.15)
    assert fit.b == pytest.approx(4, rel=0.1)
    assert fit.rmse_log == pytest.approx(0.2, rel=0.2)


def test_fit_with_other_t0():
    fit = fit_search_curve(OCC, search_time(OCC, 2.0, 10, 3), t0=2.0)

    assert (fit.a, fit.b) == (pytest.approx(10, rel=1e-3), pytest.approx(3, rel=1e-3))


def test_fitted_curve_matches_search_edge_cost():
    # the fit uses the same curve as a search edge with capacity c and flow = occupancy * c
    fit = fit_search_curve(OCC, search_time(OCC, 1.5, 19, 4))
    edge = {"type": "search", "t0": fit.t0, "a": fit.a, "b": fit.b, "capacity": 1000}

    for occ in (0.5, 0.9, 1.0):
        assert edge_time(edge, occ * 1000) == pytest.approx(fit.minutes(occ), rel=1e-9)
    assert fit.minutes_at_capacity == pytest.approx(30, rel=1e-3)


@pytest.mark.parametrize(
    "occ, minutes, match",
    [
        ([0.5, 0.8], [3, 9], "at least 3"),
        ([0.5, 0.8, 0.9], [3, 9], "same length"),
        ([0.5, 0, 0.9], [3, 9, 20], "> 0"),
        ([0.5, 0.8, 0.9], [3, -1, 20], "> 0"),
        ([0.5, np.nan, 0.9], [3, 9, 20], "NaN"),
    ],
    ids=["too-few", "length", "zero-occ", "negative-minutes", "nan"],
)
def test_bad_input_raises(occ, minutes, match):
    with pytest.raises(ValueError, match=match):
        fit_search_curve(occ, minutes)


def test_b_below_one_rejected():
    with pytest.raises(ValueError, match="b must be >= 1"):
        fit_search_curve(OCC, search_time(OCC, 1.5, 19, 4), b_range=(0.5, 5))


def test_load_and_fit_by_lot(tmp_path):
    rows = ["lot,date,arrival_time,occupancy,minutes_to_park,observer,notes"]
    for lot, (a, b) in {"P1": (19, 4), "P2": (10, 3)}.items():
        for occ in (0.5, 0.7, 0.9, 1.0):
            rows.append(f"{lot},2026-09-01,09:00,{occ},{search_time(occ, 1.5, a, b)},me,")
    rows.append("P1,2026-09-01,09:00,,12,me,occupancy not recorded")  # skipped
    rows.append("P3,2026-09-01,09:00,0.8,9,me,")  # only 1 row: no per-lot fit
    path = tmp_path / "search_times.csv"
    path.write_text("\n".join(rows) + "\n")

    df = load_search_times(path)
    fits = fit_by_lot(df)

    assert len(df) == 9
    assert set(fits) == {"all", "P1", "P2"}
    assert (fits["P1"].a, fits["P1"].b) == (pytest.approx(19, rel=1e-3), pytest.approx(4, rel=1e-3))
    assert (fits["P2"].a, fits["P2"].b) == (pytest.approx(10, rel=1e-3), pytest.approx(3, rel=1e-3))


def test_load_missing_column_raises(tmp_path):
    path = tmp_path / "search_times.csv"
    path.write_text("lot,minutes_to_park\nP1,5\n")

    with pytest.raises(ValueError, match="occupancy"):
        load_search_times(path)


def test_team_measurement_file_fits():
    # data/measurements/search_times.csv is synthetic, generated from a=19, b=4
    fits = fit_by_lot(load_search_times(DATA / "measurements" / "search_times.csv"))

    assert fits["all"].a == pytest.approx(19, rel=0.3)
    assert fits["all"].b == pytest.approx(4, rel=0.3)
    assert {"PS1", "PS2", "PS3", "G11", "GNW", "GW", "GE"} <= set(fits)
