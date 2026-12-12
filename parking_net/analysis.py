"""Experiments for the Testing and Results section of the report.

Owner: Validation role
"""

import pandas as pd
from parking_net.network import load_network
from parking_net.solver import solve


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