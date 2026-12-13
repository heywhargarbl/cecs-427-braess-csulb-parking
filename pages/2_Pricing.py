"""Page: parking price sweep (induced demand).

Owner: App and visualization role (uses analysis.price_sweep)

Sweeps the campus permit price (structures and general lots share one permit)
or the Overflow permit price with analysis.price_sweep, and charts the share of
commuters who drive and the average trip time. The "apply the marginal-cost
price" button sets the sliders to the prices from solver.marginal_cost_prices
and compares before, after and the social optimum.

Structures and general lots sell under one permit, so the marginal-cost prices
are computed with marginal_cost_prices(..., merge=[{"structure", "general"}]).
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from parking_net.analysis import price_sweep
from parking_net.network import load_network
from parking_net.scenarios import PRESETS, scale_demand
from parking_net.solver import marginal_cost_prices, solve

FOLDER = Path(__file__).parents[1] / "data" / "csulb"
MAX_PRICE = 15.0  # CSULB daily permit is $15
STEP = 0.5
# One student permit covers the structures and the general lots, so they share
# a single price. The Overflow Lot has its own, separate permit.
CAMPUS_GROUPS = ("structure", "general")


def lot_is_open(key, scenarios):
    """The Overflow permit only matters when the Overflow Lot is open."""
    return key != "overflow" or "overflow" in scenarios


@st.cache_data
def groups_of_csulb():
    G, _ = load_network(FOLDER)
    return sorted({d["price_group"] for _, _, d in G.edges(data=True) if d["price_group"]})


@st.cache_data
def sweep(scenarios, factor, fixed_prices, swept, value_of_time):
    """analysis.price_sweep over $0 to MAX_PRICE for the swept group(s).

    fixed_prices: ((group, price), ...) for the groups that stay put.
    swept: group names that all take the swept price.
    Returns a table with columns price, drive_share (0-1), mean_trip_time
    (minutes) and converged.
    """
    steps = int(MAX_PRICE / STEP) + 1
    return price_sweep(
        str(FOLDER),
        [i * STEP for i in range(steps)],
        scenarios=scenarios,
        demand_factor=factor,
        groups=swept,
        prices=dict(fixed_prices),
        value_of_time=value_of_time,
    )


@st.cache_data
def solve_at(scenarios, factor, prices, value_of_time, mode="ue"):
    """(share driving, average trip time, total travel time in minutes)."""
    G, demand = load_network(FOLDER, scenarios=scenarios)
    r = solve(
        G,
        scale_demand(demand, factor),
        mode=mode,
        prices=dict(prices),
        value_of_time=value_of_time,
    )
    return r.drive_share, r.mean_trip_time, r.total_time


@st.cache_data
def marginal_cost(scenarios, factor, value_of_time):
    """Marginal-cost prices in the form the sliders use.

    Returns {slider key: dollars per trip}: one "campus" price shared by the
    structures and general lots (they sell under one permit), and each other
    group's own price.
    """
    G, demand = load_network(FOLDER, scenarios=scenarios)
    groups = {d["price_group"] for _, _, d in G.edges(data=True) if d["price_group"]}
    campus = [g for g in CAMPUS_GROUPS if g in groups]
    per_group = marginal_cost_prices(
        G,
        scale_demand(demand, factor),
        value_of_time=value_of_time,
        merge=[set(campus)] if campus else (),
    )
    prices = {g: p for g, p in per_group.items() if g not in campus}
    if campus:
        prices["campus"] = per_group[campus[0]]
    return prices


def price_controls(groups):
    """[(widget key, label, price groups it sets)] for the price sliders."""
    campus = tuple(g for g in groups if g in CAMPUS_GROUPS)
    controls = []
    if campus:
        controls.append(("campus", "Campus permit (structures and general lots)", campus))
    for g in groups:
        if g not in campus:
            controls.append((g, f"{g.capitalize()} permit", (g,)))
    return controls


def apply_preset(controls):
    """Copy a preset into the price sliders (runs before the next rerun)."""
    preset = PRESETS[st.session_state["pricing_preset"]]
    for key, _, members in controls:
        st.session_state[f"pricing_price_{key}"] = float(preset["prices"].get(members[0], 0.0))
    st.session_state.pop("pricing_before", None)


def apply_marginal(new_prices):
    """Put the marginal-cost prices on the sliders, keeping the old ones for Undo."""
    # a second click keeps the first "before", so Undo still returns to it
    if "pricing_before" not in st.session_state:
        st.session_state["pricing_before"] = {
            k: st.session_state[f"pricing_price_{k}"] for k in new_prices
        }
    for key, price in new_prices.items():
        st.session_state[f"pricing_price_{key}"] = min(MAX_PRICE, round(price, 2))


def undo_marginal():
    for key, price in st.session_state.pop("pricing_before").items():
        st.session_state[f"pricing_price_{key}"] = price


def by_group(controls, slider_prices):
    """{price group: price} from {slider key: price}."""
    return {
        g: slider_prices[key]
        for key, _, members in controls
        if key in slider_prices
        for g in members
    }


controls = price_controls(groups_of_csulb())

st.title("Parking pricing")
st.write(
    "Raising the price of parking pushes some commuters to the non-driving "
    "option, and lowering it pulls them back. Pick how the other lots are "
    "priced, then see how one price changes the share driving and the "
    "average trip time."
)

with st.sidebar:
    st.header("Pricing inputs")
    preset_name = st.selectbox(
        "Preset",
        list(PRESETS),
        format_func=lambda k: PRESETS[k]["label"],
        key="pricing_preset",
        on_change=apply_preset,
        args=(controls,),
        help="Sets demand, the Overflow Lot and the starting prices.",
    )
    preset = PRESETS[preset_name]
    st.subheader("Current prices ($ per trip)")
    current = {}  # price group -> price
    slider_price = {}  # slider key -> price
    for key, label, members in controls:
        slider_price[key] = st.slider(
            label,
            0.0,
            MAX_PRICE,
            float(preset["prices"].get(members[0], 0.0)),
            step=STEP,
            key=f"pricing_price_{key}",
            disabled=not lot_is_open(key, preset["scenarios"]),
            help=None
            if lot_is_open(key, preset["scenarios"])
            else "The Overflow Lot is closed in this preset, so its price has no effect.",
        )
        for group in members:
            current[group] = slider_price[key]
    value_of_time = st.slider(
        "Value of time ($ per minute)",
        0.05,
        1.0,
        0.25,
        step=0.05,
        key="pricing_vot",
        help="Turns prices into minutes: a $2 price is 8 minutes at $0.25 per minute.",
    )

labels = {
    key: label for key, label, _ in controls if lot_is_open(key, preset["scenarios"])
}
sweep_key = st.selectbox(
    "Price to sweep",
    list(labels),
    format_func=labels.get,
    help="The other permit keeps the price set in the sidebar.",
)
swept = next(members for key, _, members in controls if key == sweep_key)
swept_choice = labels[sweep_key]
fixed = tuple(sorted((g, p) for g, p in current.items() if g not in swept))

scenarios = tuple(sorted(preset["scenarios"]))
table = sweep(scenarios, preset["demand_factor"], fixed, swept, value_of_time)
now_share, now_time, now_total = solve_at(
    scenarios, preset["demand_factor"], tuple(sorted(current.items())), value_of_time
)

if not table["converged"].all():
    bad = table.loc[~table["converged"], "price"]
    st.warning(
        f"The solver did not fully converge at {len(bad)} of {len(table)} "
        f"prices (from ${bad.min():.2f} to ${bad.max():.2f}), so those "
        "points on the chart are approximate."
    )

# the vertical line marks where the sliders put the swept price now
marker = slider_price[sweep_key]

col1, col2 = st.columns(2)
col1.metric("Share driving at the current prices", f"{100 * now_share:.0f}%")
col2.metric("Average trip time at the current prices", f"{now_time:.1f} min")

fig = make_subplots(specs=[[{"secondary_y": True}]])
fig.add_trace(
    go.Scatter(
        x=table["price"],
        y=100 * table["drive_share"],
        name="Share driving (%)",
        mode="lines+markers",
    ),
    secondary_y=False,
)
fig.add_trace(
    go.Scatter(
        x=table["price"],
        y=table["mean_trip_time"],
        name="Average trip time (min)",
        mode="lines+markers",
        line=dict(dash="dot"),
    ),
    secondary_y=True,
)
fig.add_vline(x=marker, line_dash="dash", line_color="#888888")
fig.update_xaxes(title_text=f"{swept_choice} ($ per trip)")
fig.update_yaxes(title_text="Share driving (%)", range=[0, 100], secondary_y=False)
fig.update_yaxes(title_text="Average trip time (min)", secondary_y=True)
fig.update_layout(height=450, legend=dict(orientation="h", y=1.1))
st.plotly_chart(fig)
st.caption(
    "Dashed vertical line: the price set by the slider. The other permit "
    "keeps the price in the sidebar."
)

st.subheader("Marginal-cost prices")
st.write(
    "A marginal-cost price charges each driver the delay they add for "
    "everyone else, at the social optimum. Applying it sets the sliders to "
    "those prices."
)
mc = {
    k: p
    for k, p in marginal_cost(scenarios, preset["demand_factor"], value_of_time).items()
    if k in labels
}
mc_text = ", ".join(
    f"{labels[k].split(' (')[0].lower()} ${p:.2f}" for k, p in mc.items()
)
st.button(
    "Apply the marginal-cost price and compare",
    on_click=apply_marginal,
    args=(mc,),
    help=f"Sets the sliders to: {mc_text}.",
)

before = st.session_state.get("pricing_before")
if before:
    factor = preset["demand_factor"]
    b_share, b_time, b_total = solve_at(
        scenarios, factor, tuple(sorted(by_group(controls, before).items())), value_of_time
    )
    o_share, o_time, o_total = solve_at(scenarios, factor, (), value_of_time, mode="so")
    st.dataframe(
        pd.DataFrame(
            [
                ("Before (your earlier prices)", b_share, b_time, b_total),
                ("Now (current sliders)", now_share, now_time, now_total),
                ("Social optimum (benchmark)", o_share, o_time, o_total),
            ],
            columns=[
                "",
                "Share driving (%)",
                "Average trip time (min)",
                "Total travel time (hours)",
            ],
        ).assign(
            **{
                "Share driving (%)": lambda d: (100 * d["Share driving (%)"]).round(1),
                "Average trip time (min)": lambda d: d["Average trip time (min)"].round(1),
                "Total travel time (hours)": lambda d: (
                    d["Total travel time (hours)"] / 60
                ).round(0),
            }
        ),
        hide_index=True,
    )
    st.caption(
        "Marginal-cost prices charge only for parking, and roads stay free, so "
        "the equilibrium gets close to the optimum but not all the way."
    )
    st.button("Undo", on_click=undo_marginal)

with st.expander("Sweep table"):
    st.dataframe(
        table.drop(columns="converged")
        .assign(drive_share=(100 * table["drive_share"]).round(1))
        .rename(
            columns={
                "price": "Price ($)",
                "drive_share": "Share driving (%)",
                "mean_trip_time": "Average trip time (min)",
            }
        ),
        hide_index=True,
    )
