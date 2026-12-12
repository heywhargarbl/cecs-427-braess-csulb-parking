"""Page: parking price sweep (induced demand).

Owner: App and visualization role (uses analysis.price_sweep)

Sweeps the price of one price group (or all campus lots) and charts the share
of commuters who drive and the average trip time. The sweep is computed here
with solver.solve for now; when analysis.price_sweep (#16) lands, replace
`sweep` with it. The page expects a table with the columns
`price`, `share_driving` (0-1) and `mean_trip_time` (minutes).

TODO: the "apply marginal-cost price" button needs the price function from #13.
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from parking_net.network import load_network
from parking_net.scenarios import PRESETS, scale_demand
from parking_net.solver import solve

FOLDER = Path(__file__).parents[1] / "data" / "csulb"
MAX_PRICE = 15.0  # CSULB daily permit is $15
STEP = 0.5
# One student permit covers the structures and the general lots, so they share
# a single price. The Overflow Lot has its own, separate permit.
CAMPUS_GROUPS = ("structure", "general")


@st.cache_data
def groups_of_csulb():
    G, _ = load_network(FOLDER)
    return sorted({d["price_group"] for _, _, d in G.edges(data=True) if d["price_group"]})


@st.cache_data
def sweep(scenarios, factor, fixed_prices, swept, value_of_time):
    """Solve the user equilibrium at each price of the swept group(s).

    fixed_prices: ((group, price), ...) for the groups that stay put.
    swept: group names that all take the swept price.
    Returns a table with columns price, share_driving, mean_trip_time.
    """
    G, demand = load_network(FOLDER, scenarios=scenarios)
    demand = scale_demand(demand, factor)
    rows = []
    steps = int(MAX_PRICE / STEP) + 1
    for i in range(steps):
        price = i * STEP
        prices = {**dict(fixed_prices), **{g: price for g in swept}}
        r = solve(G, demand, prices=prices, value_of_time=value_of_time)
        rows.append(
            {
                "price": price,
                "share_driving": r.drive_share,
                "mean_trip_time": r.mean_trip_time,
            }
        )
    return pd.DataFrame(rows)


@st.cache_data
def solve_at(scenarios, factor, prices, value_of_time):
    """(share driving, average trip time) at one set of prices."""
    G, demand = load_network(FOLDER, scenarios=scenarios)
    r = solve(
        G,
        scale_demand(demand, factor),
        prices=dict(prices),
        value_of_time=value_of_time,
    )
    return r.drive_share, r.mean_trip_time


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

labels = {key: label for key, label, _ in controls}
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
now_share, now_time = solve_at(
    scenarios, preset["demand_factor"], tuple(sorted(current.items())), value_of_time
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
        y=100 * table["share_driving"],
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

st.button(
    "Apply the marginal-cost price and compare",
    disabled=True,
    help="Coming soon: needs the marginal-cost price function (#13).",
)

with st.expander("Sweep table"):
    st.dataframe(
        table.assign(share_driving=(100 * table["share_driving"]).round(1)).rename(
            columns={
                "price": "Price ($)",
                "share_driving": "Share driving (%)",
                "mean_trip_time": "Average trip time (min)",
            }
        ),
        hide_index=True,
    )
