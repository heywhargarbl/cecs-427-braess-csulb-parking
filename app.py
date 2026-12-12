"""Streamlit app: main page.

Owner: App and visualization role
Run:   uv run streamlit run app.py

Sidebar inputs go to the solver; the page shows average trip time (equilibrium
and social optimum), price of anarchy, share driving, the network drawing and a
table of lots. "Before" is the dataset as shipped: no scenarios, nothing
closed, demand x1.0, original capacities, no prices.
"""

from pathlib import Path

import networkx as nx
import pandas as pd
import streamlit as st

from parking_net.network import load_network
from parking_net.scenarios import PRESETS, list_scenarios, scale_demand
from parking_net.solver import solve
from parking_net.viz import draw_network, edge_delay

DATA = Path(__file__).parent / "data"
DATASETS = ["csulb", "braess"]
DEFAULT_VALUE_OF_TIME = 0.25  # dollars per minute (same default as solve)
MAX_PRICE = 15.0  # CSULB daily permit is $15
# One student permit covers the structures and the general lots, so they share
# a single price. The Overflow Lot has its own, separate permit.
CAMPUS_GROUPS = ("structure", "general")


@st.cache_data
def base_network(dataset):
    """Network with nothing enabled, closed or changed: the 'before' case."""
    G, demand = load_network(DATA / dataset)
    return G, demand


def lots_of(G):
    """{lot id: (capacity, price_group)} from the search edges."""
    return {
        d["lot"]: (d["capacity"], d["price_group"])
        for _, _, d in G.edges(data=True)
        if d["type"] == "search"
    }


@st.cache_data
def run(dataset, scenarios, closed, factor, capacities, prices, value_of_time):
    """Solve UE and SO for one set of inputs. Arguments are hashable tuples."""
    G, demand = load_network(DATA / dataset, scenarios=scenarios, closed_lots=closed)
    caps = dict(capacities)
    for _, _, d in G.edges(data=True):
        if d["type"] == "search" and d["lot"] in caps:
            d["capacity"] = caps[d["lot"]]
    demand = scale_demand(demand, factor)
    price_dict = dict(prices)
    ue = solve(G, demand, mode="ue", prices=price_dict, value_of_time=value_of_time)
    so = solve(G, demand, mode="so", value_of_time=value_of_time)
    return G, ue, so


def lot_table(G, result):
    """One row per open lot: cars, capacity, % full, search time."""
    rows = []
    for u, v, d in G.edges(data=True):
        if d["type"] != "search":
            continue
        cars = result.flows[(u, v)]
        rows.append(
            {
                "Lot": d["lot"],
                "Cars": round(cars),
                "Capacity": round(d["capacity"]),
                "% full": round(100 * cars / d["capacity"], 1),
                "Search time (min)": round(result.edge_times[(u, v)], 1),
            }
        )
    return pd.DataFrame(rows)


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


def apply_preset(dataset, available, groups):
    """Copy a preset into the sidebar widgets (runs before the next rerun)."""
    preset = PRESETS.get(st.session_state.get(f"{dataset}_preset"))
    if preset is None:
        return
    st.session_state[f"{dataset}_demand"] = preset["demand_factor"]
    st.session_state[f"{dataset}_scenarios"] = [
        s for s in preset["scenarios"] if s in available
    ]
    for key, _, members in price_controls(groups):
        st.session_state[f"{dataset}_price_{key}"] = float(
            preset["prices"].get(members[0], 0.0)
        )


st.set_page_config(page_title="CSULB Parking Network", layout="wide")
st.title("CSULB parking network")

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Inputs")
    dataset = st.selectbox("Dataset", DATASETS)
    G0, demand0 = base_network(dataset)
    lots = lots_of(G0)
    groups = sorted({g for _, g in lots.values() if g})
    available = list_scenarios(DATA / dataset)

    st.selectbox(
        "Preset",
        ["Custom", *PRESETS],
        format_func=lambda k: PRESETS[k]["label"] if k in PRESETS else k,
        key=f"{dataset}_preset",
        on_change=apply_preset,
        args=(dataset, available, groups),
        help="Fills in demand, scenarios and prices below. You can still change them.",
    )
    factor = st.slider(
        "Demand level",
        0.5,
        1.5,
        1.0,
        step=0.05,
        key=f"{dataset}_demand",
        help="1.0 is the dataset's demand (CSULB: the 9-11 AM peak).",
    )
    scenarios = st.multiselect(
        "Scenarios",
        available,
        key=f"{dataset}_scenarios",
        disabled=not available,
    )

    closed = []
    capacities = {}
    prices = {}
    if lots:
        closed = st.multiselect("Closed lots", sorted(lots), key=f"{dataset}_closed")
        with st.expander("Lot capacity (spaces)"):
            for lot, (cap, _) in sorted(lots.items()):
                capacities[lot] = st.number_input(
                    lot, min_value=1, value=int(cap), step=50, key=f"{dataset}_cap_{lot}"
                )
        st.subheader("Parking prices ($ per trip)")
        for key, label, members in price_controls(groups):
            price = st.slider(
                label, 0.0, MAX_PRICE, 0.0, step=0.25, key=f"{dataset}_price_{key}"
            )
            for group in members:
                prices[group] = price
    value_of_time = st.slider(
        "Value of time ($ per minute)",
        0.05,
        1.0,
        DEFAULT_VALUE_OF_TIME,
        step=0.05,
        help="Turns prices into minutes: a $2 price is 8 minutes at $0.25 per minute.",
    )

# ------------------------------------------------------------------ solve
try:
    G, ue, so = run(
        dataset,
        tuple(sorted(scenarios)),
        tuple(sorted(closed)),
        factor,
        tuple(sorted(capacities.items())),
        tuple(sorted((g, p) for g, p in prices.items() if p > 0)),
        value_of_time,
    )
except nx.NetworkXNoPath:
    st.error(
        "With these closures some commuters have no way to reach their "
        "destination. Reopen a lot or remove a closure and try again."
    )
    st.stop()

before_G, before, _ = run(dataset, (), (), 1.0, (), (), DEFAULT_VALUE_OF_TIME)

# --------------------------------------------------------------- headline
change = ue.mean_trip_time - before.mean_trip_time
poa = ue.total_time / so.total_time if so.total_time else 1.0

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Average trip time (equilibrium)",
    f"{ue.mean_trip_time:.1f} min",
    delta=f"{change:+.1f} min vs before" if abs(change) >= 0.05 else None,
    delta_color="inverse",  # longer trips are bad, so show them in red
)
col2.metric(
    "Average trip time (optimum)",
    f"{so.mean_trip_time:.1f} min",
    help="Social optimum: routes chosen to minimize everyone's total time.",
)
col3.metric(
    "Price of anarchy",
    f"{poa:.2f}",
    help=(
        "Equilibrium total time at the current prices / best possible total "
        "time (which ignores prices). 1.00 means no loss. With no prices set "
        "this is the textbook value."
    ),
)
col4.metric(
    "Share driving",
    "n/a" if ue.drive_share is None else f"{100 * ue.drive_share:.0f}%",
    help="Share of commuters who park. Needs a non-driving option in the dataset.",
)
if not ue.converged:
    st.warning(
        f"The solver stopped at its iteration limit (gap {ue.gap:.1e}), "
        "so the numbers are approximate."
    )

# ----------------------------------------------------- before / after
st.subheader("Before and after")
cmp_cols = st.columns(2)
for col, name, res in [(cmp_cols[0], "Before", before), (cmp_cols[1], "Now", ue)]:
    col.metric(f"{name}: average trip time", f"{res.mean_trip_time:.1f} min")
    share = "n/a" if res.drive_share is None else f"{100 * res.drive_share:.0f}%"
    col.metric(f"{name}: share driving", share)

# ---------------------------------------------------------------- drawing
flow_max = max(max(ue.flows.values()), max(before.flows.values()), 1)
delay_max = max(
    max(edge_delay(G, ue).values(), default=0),
    max(edge_delay(before_G, before).values(), default=0),
    1,
)
fig = draw_network(G, ue, flow_max=flow_max, delay_max=delay_max)
fig.update_layout(height=1000)
fig.update_traces(textfont_size=11, selector=dict(name="nodes"))
st.plotly_chart(fig)
st.caption(
    "Line width: number of cars. Color: delay from traffic. "
    "Dashed: unused. Hover over the middle of a line for details."
)

st.subheader("Lots")
table = lot_table(G, ue)
if table.empty:
    st.info("This dataset has no parking lots.")
else:
    st.dataframe(table, hide_index=True)
