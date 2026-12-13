"""Experiments for the Testing and Results section of the report.

Owner: Validation role
"""

from pathlib import Path

import pandas as pd
from parking_net.network import load_network
from parking_net.scenarios import PRESETS
from parking_net.solver import solve

CSULB = Path(__file__).parents[1] / "data" / "csulb"
PEAK = PRESETS["peak"]
BASE_VOT = 0.25
PEAK_SCENARIOS = tuple(PEAK["scenarios"])

# (setting, values) changed one at a time around the base case
SETTINGS = [
    ("capacity", (0.7, 1.3)),
    ("demand", (0.7, 1.3)),
    ("vot", (0.15, 0.35)),
    ("alt", (0.7, 1.3)),
]


def braess_check(folder, scenario, **kwargs):
    """Compare average trip time with and without a scenario"""

    graph_without, demand_without = load_network(folder)
    graph_with, demand_with = load_network(folder, scenarios=(scenario,))

    result_without = solve(graph_without, demand_without, **kwargs)
    result_with = solve(graph_with, demand_with, **kwargs)

    return pd.DataFrame([
        {
            "scenario": "without",
            "mean_trip_time": result_without.mean_trip_time,
            "converged": result_without.converged
        },
        {
            "scenario": "with",
            "mean_trip_time": result_with.mean_trip_time,
            "converged": result_with.converged
        }
    ])


def price_sweep(folder, sweep_prices, scenarios=(), demand_factor=1.0,
                groups=None, **kwargs):
    """Compare driving share and average trip time across parking prices"""

    graph, traffic_demand = load_network(folder, scenarios=scenarios)

    traffic_demand = [
        (start, end, trips * demand_factor)
        for start, end, trips in traffic_demand
    ]

    price_groups = {
        data["price_group"]
        for _, _, data in graph.edges(data=True)
        if data.get("price_group") is not None
    }

    if groups is not None:
        price_groups = groups

    results = []
    base_prices = kwargs.pop("prices", None) or {}

    for price in sweep_prices:
        parking_prices = base_prices.copy()
        parking_prices.update({group: price for group in price_groups})

        result = solve(
            graph, traffic_demand,
            prices=parking_prices, **kwargs
        )

        results.append({
            "price": price,
            "drive_share": result.drive_share,
            "mean_trip_time": result.mean_trip_time,
            "converged": result.converged
        })

    return pd.DataFrame(results)


def sensitivity(folder, **kwargs):
    """Test how changes in network conditions affect solver results"""

    results = []

    capacity_values = [0.7, 1.0, 1.3]
    demand_values = [0.7, 1.0, 1.3]
    time_values = [0.15, 0.25, 0.35]
    alternative_values = [0.7, 1.0, 1.3]

    experiments = {
        "capacity": capacity_values,
        "demand": demand_values,
        "value_of_time": time_values,
        "alternative_cost": alternative_values
    }

    for experiment, values in experiments.items():
        for value in values:
            graph, traffic_demand = load_network(folder)
            solver_options = kwargs.copy()

            if experiment == "capacity":
                for _, _, data in graph.edges(data=True):
                    if data["type"] in ("road", "search"):
                        data["capacity"] *= value

            elif experiment == "demand":
                traffic_demand = [
                    (start, end, trips * value)
                    for start, end, trips in traffic_demand
                ]

            elif experiment == "value_of_time":
                solver_options["value_of_time"] = value

                if not solver_options.get("prices"):
                    solver_options["prices"] = {
                        data["price_group"]: 4
                        for _, _, data in graph.edges(data=True)
                        if data.get("price_group") is not None
                    }

            elif experiment == "alternative_cost":
                for _, _, data in graph.edges(data=True):
                    if data["type"] == "alt":
                        data["t0"] *= value

            result = solve(graph, traffic_demand, **solver_options)

            results.append({
                "experiment": experiment,
                "value": value,
                "mean_trip_time": result.mean_trip_time,
                "drive_share": result.drive_share,
                "converged": result.converged
            })

    return pd.DataFrame(results)


def build(scenarios, setting, value, folder=CSULB):
    """The CSULB network with one assumption changed."""
    G, demand = load_network(folder, scenarios=scenarios)
    for _, _, d in G.edges(data=True):
        if setting == "capacity" and d["type"] in ("road", "search"):
            d["capacity"] *= value
        elif setting == "alt" and d["type"] == "alt":
            d["t0"] *= value
    if setting == "demand":
        demand = [(a, b, trips * value) for a, b, trips in demand]
    return G, demand


def run_setting(setting, value, folder=CSULB):
    """The two conclusions under one setting (setting None is the base case)."""
    vot = value if setting == "vot" else BASE_VOT
    G1, d1 = build(PEAK_SCENARIOS, setting, value, folder=folder)
    without = solve(G1, d1, value_of_time=vot)
    optimum = solve(G1, d1, mode="so")
    priced = solve(G1, d1, prices=PEAK["prices"], value_of_time=vot)
    results = [without, optimum, priced]
    connector = None
    # the connector test has no prices, and the value of time only matters when
    # prices are set, so it is not repeated for the value-of-time rows
    if setting != "vot":
        G2, d2 = build((*PEAK_SCENARIOS, "connector"), setting, value, folder=folder)
        with_connector = solve(G2, d2)
        results.append(with_connector)
        connector = with_connector.mean_trip_time - without.mean_trip_time
    return {
        "connector": connector,
        "gap_none": 100 * (without.total_time / optimum.total_time - 1),
        "gap_priced": 100 * (priced.total_time / optimum.total_time - 1),
        "share_priced": 100 * priced.drive_share,
        "converged": all(r.converged for r in results),
    }


def conclusions(folder=CSULB):
    """Both findings for the base case and each setting in SETTINGS.

    One row per run: setting (missing/NaN = base case), value, connector (minutes the
    connector adds, NaN for value-of-time rows), gap_none, gap_priced,
    share_priced, converged.
    """
    rows = [{"setting": None, "value": 1.0, **run_setting(None, 1.0, folder)}]
    for setting, values in SETTINGS:
        rows += [
            {"setting": setting, "value": v, **run_setting(setting, v, folder)}
            for v in values
        ]

    return pd.DataFrame(rows)
