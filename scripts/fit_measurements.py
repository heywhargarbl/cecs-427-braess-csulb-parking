"""Fit search curves from the team's field measurements.

Owner: Field data role
Run:   uv run python scripts/fit_measurements.py [path/to/search_times.csv] [--t0 1.5]

Prints a and b for the search edges, fitted on all rows and per lot, as values
to copy into the a and b columns of data/csulb/edges.csv (search rows). Blank
a / b there mean the team default (a=19, b=4).
"""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from parking_net.calibration import DEFAULT_T0, fit_by_lot, load_search_times  # noqa: E402

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "data" / "measurements" / "search_times.csv"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", nargs="?", default=DEFAULT_PATH, type=Path)
    parser.add_argument("--t0", type=float, default=DEFAULT_T0, help="search time in an empty lot (min)")
    args = parser.parse_args(argv)

    df = load_search_times(args.path)
    if df.empty:
        raise SystemExit(f"no rows with occupancy and minutes_to_park in {args.path}")

    fits = fit_by_lot(df, t0=args.t0)
    print(f"Search curve t = t0 * (1 + a * occupancy^b), t0 = {args.t0} min, from {args.path}\n")
    print(f"{'lot':<6} {'n':>4} {'a':>8} {'b':>6} {'min at 100% full':>17} {'rmse(log)':>10}")
    for lot, fit in fits.items():
        print(f"{lot:<6} {fit.n:>4} {fit.a:>8.2f} {fit.b:>6.2f} {fit.minutes_at_capacity:>17.1f} {fit.rmse_log:>10.3f}")

    pooled = fits["all"]
    print(f"\nTo use the pooled fit, set a={pooled.a:.2f}, b={pooled.b:.2f} on every search row "
          "of data/csulb/edges.csv (or per lot from the table above).")

    if "observer" not in df.columns:
        return
    synthetic = df["observer"].astype(str).str.strip().str.lower() == "synthetic"
    if synthetic.all():
        print("\nNOTE: every row is synthetic (observer = synthetic). They were generated from "
              "the default curve (a=19, b=4), so this fit only recovers that assumption; "
              "it is not evidence for it.")
    elif synthetic.any():
        print(f"\nNOTE: {int(synthetic.sum())} of {len(df)} rows are synthetic, not observed.")


if __name__ == "__main__":
    main()
