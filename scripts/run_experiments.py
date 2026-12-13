"""Run the report's test scenarios and save results to results/.

Owner: Validation role
Run:   uv run python scripts/run_experiments.py
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import pandas as pd
import matplotlib.pyplot as plt
from parking_net.analysis import braess_check, price_sweep, sensitivity, conclusions
from parking_net.scenarios import PRESETS

ROOT = Path(__file__).resolve().parents[1]


def main():
    results_folder = ROOT / "results"
    results_folder.mkdir(exist_ok=True)

    braess_results = braess_check(ROOT / "data" / "braess", "shortcut")
    braess_results.to_csv(
        results_folder / "braess_results.csv", index=False
    )

    parking_prices = [0, 2, 4, 6, 8, 10]

    price_results = price_sweep(ROOT / "data" / "csulb", parking_prices)
    price_results.to_csv(
        results_folder / "price_results.csv", index=False
    )

    sensitivity_results = sensitivity(
        ROOT / "data" / "csulb",
        prices=PRESETS["peak"]["prices"]
    )
    sensitivity_results.to_csv(
        results_folder / "sensitivity_results.csv", index=False
    )
    conclusions_results = conclusions(ROOT / "data" / "csulb")
    conclusions_results["connector_hurts"] = (
        conclusions_results["connector"].apply(
            lambda value: None if pd.isna(value) else value > 0.1
        )
    )
    conclusions_results["prices_help"] = (
        conclusions_results["gap_priced"]
        <= 0.5 * conclusions_results["gap_none"]
    )
    conclusions_results.to_csv(
        results_folder / "conclusions.csv", index=False
    )
    plt.bar(
        braess_results["scenario"],
        braess_results["mean_trip_time"]
    )
    plt.title("Braess Paradox")
    plt.xlabel("Shortcut scenario")
    plt.ylabel("Average trip time (minutes)")
    plt.tight_layout()
    plt.savefig(results_folder / "braess_chart.png", dpi=200)
    plt.close()

    plt.plot(
        price_results["price"],
        price_results["drive_share"] * 100,
        marker="o"
    )
    plt.title("Parking Price vs Driving Share")
    plt.xlabel("Parking price ($)")
    plt.ylabel("Driving share (%)")
    plt.tight_layout()
    plt.savefig(results_folder / "driving_share_chart.png", dpi=200)
    plt.close()

    plt.plot(
        price_results["price"],
        price_results["mean_trip_time"],
        marker="o"
    )
    plt.title("Parking Price vs Average Trip Time")
    plt.xlabel("Parking price ($)")
    plt.ylabel("Average trip time (minutes)")
    plt.tight_layout()
    plt.savefig(results_folder / "trip_time_chart.png", dpi=200)
    plt.close()

    for experiment in sensitivity_results["experiment"].unique():

        experiment_data = sensitivity_results[
            sensitivity_results["experiment"] == experiment
        ]

        plt.plot(
            experiment_data["value"],
            experiment_data["mean_trip_time"],
            marker="o"
        )
        plt.title(f"Sensitivity: {experiment}")
        plt.xlabel(experiment)
        plt.ylabel("Average trip time (minutes)")
        plt.tight_layout()
        plt.savefig(
            results_folder / f"{experiment}_chart.png",
            dpi=200
        )
        plt.close()

    setting_labels = []

    for _, row in conclusions_results.iterrows():
        if pd.isna(row["setting"]):
            setting_labels.append("Base case")
        else:
            setting_labels.append(
                f'{row["setting"]}: {row["value"]:g}'
            )

    plt.figure(figsize=(10, 5))

    plt.plot(
        setting_labels,
        conclusions_results["gap_none"],
        marker="o",
        label="No prices"
    )

    plt.plot(
        setting_labels,
        conclusions_results["gap_priced"],
        marker="o",
        label="Permit prices"
    )

    plt.title("Efficiency Gap With and Without Parking Prices")
    plt.ylabel("Efficiency gap (%)")
    plt.xlabel("Setting")
    plt.xticks(rotation=45, ha="right")
    plt.legend()
    plt.tight_layout()
    plt.savefig(results_folder / "gap_comparison.png", dpi=200)
    plt.close()

    connector_results = conclusions_results.dropna(subset=["connector"])

    connector_labels = [
        setting_labels[i] for i in connector_results.index
    ]

    plt.figure(figsize=(10, 5))

    plt.bar(
        connector_labels,
        connector_results["connector"]
    )

    plt.axhline(0, color="black")
    plt.axhline(0.1, linestyle="--", label="Connector hurts threshold")
    plt.title("Connector Impact on Average Trip Time")
    plt.xlabel("Setting")
    plt.ylabel("Additional trip time (minutes)")
    plt.xticks(rotation=45, ha="right")
    plt.legend()
    plt.tight_layout()
    plt.savefig(results_folder / "connector_impact.png", dpi=200)
    plt.close()

    print("Braess results:")
    print(braess_results)

    print("\nPrice sweep results:")
    print(price_results)

    print("\nSensitivity results:")
    print(sensitivity_results)

    print("\nAll results and charts saved to results/")


if __name__ == "__main__":
    main()