"""Named scenarios and demand presets.

Owner: App and visualization role (with Campus network)

A preset is a dict the app can apply to its sidebar and pass to the solver:
    demand_factor: multiply the dataset's demand by this (see scale_demand)
    scenarios:     scenario edge names to enable (see list_scenarios)
    prices:        parking price per price_group, dollars per trip
"""

from pathlib import Path

import pandas as pd

# Fall 2026 CSULB prices (PTS fee schedule and Overflow Parking page, see
# data/README.md). A pass is turned into dollars per trip by spreading it over
# the days a student parks: we assume 4 days a week (team assumption).
DAYS_PER_WEEK = 4
SEMESTER_PASS = 259  # student permit, structures and general lots
SEMESTER_WEEKS = 15
# Overflow permit: valid at the Overflow Lot Aug 24 - Sep 24, then on campus as
# a regular student permit until the semester ends, so it buys the same 15
# weeks as the $259 permit.
OVERFLOW_PASS = 150


def pass_price_per_trip(pass_price, weeks, days_per_week=DAYS_PER_WEEK):
    """Dollars per trip for a pass: pass_price / (weeks * days_per_week)."""
    return round(pass_price / (weeks * days_per_week), 2)


PEAK_PRICES = {
    "structure": pass_price_per_trip(SEMESTER_PASS, SEMESTER_WEEKS),  # 4.32
    "general": pass_price_per_trip(SEMESTER_PASS, SEMESTER_WEEKS),  # 4.32
    "overflow": pass_price_per_trip(OVERFLOW_PASS, SEMESTER_WEEKS),  # 2.50
}

PRESETS = {
    # data/csulb/demand.csv is the 9-11 AM peak: 11,200 commuters, just above
    # the 11,031 modelled spaces (see data/README.md).
    "peak": {
        "label": "Peak (first weeks of semester)",
        "demand_factor": 1.0,
        "scenarios": ["overflow"],  # the Overflow Lot is open
        "prices": dict(PEAK_PRICES),
    },
    # demand_factor is a team estimate, not measured.
    "normal": {
        "label": "Normal",
        "demand_factor": 0.8,
        "scenarios": [],  # Overflow Lot is closed
        "prices": dict(PEAK_PRICES),  # same prices; the overflow price is unused while the lot is closed
    },
}


def scale_demand(demand, factor):
    """Return a new demand list with every trip count multiplied by factor.

    demand: [(origin, destination, trips), ...] as returned by load_network.
    The input is not modified. factor 0 gives zero trips on every pair.
    """
    if factor < 0:
        raise ValueError(f"factor must be >= 0, got {factor!r}")
    return [(o, d, trips * factor) for o, d, trips in demand]


def list_scenarios(folder):
    """Sorted scenario names in folder/edges.csv (the `scenario` column).

    These are the names load_network accepts in `scenarios=`. A dataset with
    no scenario edges (or no `scenario` column) gives [].
    """
    # same reading rules as load_network, so a scenario named "NA" or "null"
    # is listed here exactly when load_network can use it
    edges = pd.read_csv(
        Path(folder) / "edges.csv", keep_default_na=False, na_values=[""], dtype=str
    )
    if "scenario" not in edges.columns:
        return []
    names = edges["scenario"].dropna().astype(str).str.strip()
    return sorted(set(names[names != ""]))
