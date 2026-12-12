"""Fit search-curve parameters from the team's field measurements.

Owner: Field data role

A search edge costs t(x) = t0 * (1 + a * occupancy ** b) minutes, where
occupancy = flow / capacity (see network.edge_time). Given observed
(occupancy, minutes_to_park) pairs, fit_search_curve finds a and b.

t0 (search time in an empty lot) is held fixed (default 1.5 min, the team
value): peak-hour observations are taken when lots are already well over half
full, so they say almost nothing about t0.

The fit minimizes squared error of log(minutes): search times vary by a factor,
not by a fixed number of minutes, so a 5 min miss at 40 min should count less
than a 5 min miss at 3 min. Only numpy is used (no scipy in the project deps).
"""

from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

DEFAULT_T0 = 1.5
REQUIRED_COLUMNS = ("lot", "occupancy", "minutes_to_park")


@dataclass
class SearchFit:
    t0: float
    a: float
    b: float
    n: int  # number of observations used
    rmse_log: float  # root mean squared error of log(minutes)

    def minutes(self, occupancy):
        """Fitted search time in minutes at an occupancy (0 = empty, 1 = full)."""
        return search_time(occupancy, self.t0, self.a, self.b)

    @property
    def minutes_at_capacity(self):
        return self.minutes(1.0)


def search_time(occupancy, t0, a, b):
    """t0 * (1 + a * occupancy ** b): the search-edge curve with flow / capacity = occupancy."""
    return t0 * (1 + a * np.asarray(occupancy, dtype=float) ** b)


def _golden_min(f, lo, hi, tol=1e-7, max_iter=200):
    """Minimize a 1-D unimodal function on [lo, hi] (golden-section search)."""
    g = (math.sqrt(5) - 1) / 2
    c, d = hi - g * (hi - lo), lo + g * (hi - lo)
    fc, fd = f(c), f(d)
    for _ in range(max_iter):
        if hi - lo < tol:
            break
        if fc < fd:
            hi, d, fd = d, c, fc
            c = hi - g * (hi - lo)
            fc = f(c)
        else:
            lo, c, fc = c, d, fd
            d = lo + g * (hi - lo)
            fd = f(d)
    return (lo + hi) / 2


def fit_search_curve(occupancy, minutes, t0=DEFAULT_T0, b_range=(1.0, 10.0)):
    """Fit a and b in t = t0 * (1 + a * occupancy ** b) to observations.

    Args:
        occupancy: fraction of spaces taken when each driver arrived (> 0).
        minutes: observed minutes to park, same length (> 0).
        t0: search time in an empty lot, held fixed.
        b_range: b is searched in this range (b >= 1 keeps the cost
            function convex, which the solver relies on).

    Returns:
        SearchFit with the fitted a and b.

    Raises:
        ValueError: fewer than 3 points, mismatched lengths, or values <= 0.
    """
    x = np.asarray(occupancy, dtype=float)
    t = np.asarray(minutes, dtype=float)
    if x.shape != t.shape or x.ndim != 1:
        raise ValueError("occupancy and minutes must be 1-D and the same length")
    if len(x) < 3:
        raise ValueError(f"need at least 3 observations to fit 2 parameters, got {len(x)}")
    if np.any(~np.isfinite(x)) or np.any(~np.isfinite(t)):
        raise ValueError("occupancy and minutes must not contain NaN or inf")
    if np.any(x <= 0) or np.any(t <= 0):
        raise ValueError("occupancy and minutes must be > 0")
    if t0 <= 0:
        raise ValueError(f"t0 must be > 0, got {t0!r}")
    if b_range[0] < 1:
        raise ValueError("b must be >= 1 (the solver needs a convex cost)")

    log_t = np.log(t)

    def sse(log_a, b):
        r = log_t - np.log(t0 * (1 + math.exp(log_a) * x**b))
        return float(r @ r)

    def best_log_a(b):
        # for a fixed b the error is unimodal in log(a); a from ~1e-4 to ~2e4
        return _golden_min(lambda la: sse(la, b), -9.0, 10.0)

    # coarse grid over b, then refine around the best grid point
    grid = np.arange(b_range[0], b_range[1] + 1e-9, 0.1)
    errs = [sse(best_log_a(b), b) for b in grid]
    i = int(np.argmin(errs))
    lo, hi = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
    b = _golden_min(lambda bb: sse(best_log_a(bb), bb), lo, hi) if hi > lo else grid[i]
    log_a = best_log_a(b)

    return SearchFit(
        t0=t0,
        a=math.exp(log_a),
        b=float(b),
        n=len(x),
        rmse_log=math.sqrt(sse(log_a, b) / len(x)),
    )


def load_search_times(path):
    """Read search_times.csv; keep rows with a usable occupancy and time."""
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing column(s) {missing}")
    df["occupancy"] = pd.to_numeric(df["occupancy"], errors="coerce")
    df["minutes_to_park"] = pd.to_numeric(df["minutes_to_park"], errors="coerce")
    ok = (df["occupancy"] > 0) & (df["minutes_to_park"] > 0)
    return df[ok].reset_index(drop=True)


def fit_by_lot(df, t0=DEFAULT_T0, min_points=3):
    """{"all": fit on every row, <lot>: fit per lot with >= min_points rows}."""
    fits = {"all": fit_search_curve(df["occupancy"], df["minutes_to_park"], t0=t0)}
    for lot, rows in df.groupby("lot", sort=True):
        if len(rows) >= min_points:
            fits[lot] = fit_search_curve(rows["occupancy"], rows["minutes_to_park"], t0=t0)
    return fits
