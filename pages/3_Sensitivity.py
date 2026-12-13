"""Page: sensitivity analysis (which conclusions hold).

Owner: Validation role

Our inputs are estimates, so this page changes one assumption at a time
(capacity, demand, value of time, the non-driving trip time) and re-tests the
two headline findings at the peak with the Overflow Lot open:

1. Braess effect: adding the connector road raises the average trip time.
2. Pricing: the real permit prices close most of the gap between the
   equilibrium and the social optimum.
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from parking_net.network import load_network
from parking_net.scenarios import PRESETS
from parking_net.solver import solve

FOLDER = Path(__file__).parents[1] / "data" / "csulb"
PEAK = PRESETS["peak"]
BASE_VOT = 0.25
CONNECTOR_MIN = 0.1  # minutes of extra trip time that count as "hurts"
PRICES_HELP = 0.5  # prices help if they cut the gap to at most this share

# (setting, label, values)
EXPERIMENTS = [
    ("capacity", "Lot and road capacity", (0.7, 1.3)),
    ("demand", "Demand", (0.7, 1.3)),
    ("vot", "Value of time ($/min)", (0.15, 0.35)),
    ("alt", "Non-driving trip time", (0.7, 1.3)),
]


def build(scenarios, setting, value):
    """The CSULB network with one assumption changed."""
    G, demand = load_network(FOLDER, scenarios=scenarios)
    for _, _, d in G.edges(data=True):
        if setting == "capacity" and d["type"] in ("road", "search"):
            d["capacity"] *= value
        elif setting == "alt" and d["type"] == "alt":
            d["t0"] *= value
    if setting == "demand":
        demand = [(a, b, trips * value) for a, b, trips in demand]
    return G, demand


@st.cache_data
def run_setting(setting, value):
    """The two conclusions under one setting (setting None is the base case)."""
    vot = value if setting == "vot" else BASE_VOT
    G1, d1 = build(("overflow",), setting, value)
    without = solve(G1, d1, value_of_time=vot)
    optimum = solve(G1, d1, mode="so")
    priced = solve(G1, d1, prices=PEAK["prices"], value_of_time=vot)
    results = [without, optimum, priced]
    connector = None
    # the connector test has no prices, and the value of time only matters when
    # prices are set, so it is not repeated for the value-of-time rows
    if setting != "vot":
        G2, d2 = build(("overflow", "connector"), setting, value)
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


def settings():
    yield "Base case", None, 1.0
    for setting, label, values in EXPERIMENTS:
        for value in values:
            yield f"{label}: {value:g}" + ("x" if setting != "vot" else ""), setting, value


st.title("Sensitivity analysis")
st.write(
    "Several inputs are estimates, so we change one at a time and re-test the two "
    "main findings at the peak with the Overflow Lot open."
)

rows = []
for name, setting, value in settings():
    r = run_setting(setting, value)
    rows.append(
        {
            "Setting": name,
            "Connector adds (min)": (
                None if r["connector"] is None else round(r["connector"], 2)
            ),
            "Gap, no prices (%)": round(r["gap_none"], 1),
            "Gap, permit prices (%)": round(r["gap_priced"], 1),
            "Share driving with prices (%)": round(r["share_priced"]),
            "Connector hurts": (
                None if r["connector"] is None else r["connector"] > CONNECTOR_MIN
            ),
            "Prices help": r["gap_priced"] <= PRICES_HELP * r["gap_none"],
            "Converged": r["converged"],
        }
    )
table = pd.DataFrame(rows)
n = len(table)
connector_rows = table["Connector hurts"].dropna().astype(bool)
hurts, n_connector = int(connector_rows.sum()), len(connector_rows)
helps = int(table["Prices help"].sum())

col1, col2 = st.columns(2)
col1.metric(
    "Connector road makes trips slower",
    f"{hurts} of {n_connector} settings",
    help=(
        "Adding the connector raises the average trip time by more than "
        f"{CONNECTOR_MIN} min."
    ),
)
col2.metric(
    "Permit prices close the gap",
    f"{helps} of {n} settings",
    help=(
        "The gap is how far total travel time is above the social optimum. Prices "
        f"help when they cut it to at most {PRICES_HELP:.0%} of the no-price gap."
    ),
)
if not table["Converged"].all():
    st.warning(
        "The solver did not fully converge for some settings, so those rows "
        "are approximate."
    )

fig = go.Figure()
fig.add_bar(x=table["Setting"], y=table["Gap, no prices (%)"], name="No prices")
fig.add_bar(
    x=table["Setting"],
    y=table["Gap, permit prices (%)"],
    name="Permit prices ($4.32, $2.50)",
)
fig.update_layout(
    barmode="group",
    height=420,
    yaxis_title="Total travel time above the optimum (%)",
    legend=dict(orientation="h", y=1.12),
)
st.subheader("Do permit prices close the gap?")
st.plotly_chart(fig)

fig2 = go.Figure(go.Bar(x=table["Setting"], y=table["Connector adds (min)"]))
fig2.add_hline(y=0, line_color="#888888")
fig2.update_layout(height=380, yaxis_title="Average trip time added by the connector (min)")
st.subheader("Does the connector road hurt?")
st.plotly_chart(fig2)

st.subheader("All settings")
st.dataframe(table.drop(columns="Converged"), hide_index=True)
st.caption(
    "Peak demand with the Overflow Lot open. Prices are the current permits "
    "($4.32 campus, $2.50 Overflow). The connector test has no prices, so the value "
    "of time does not affect it and those rows are blank. 'Gap' is total travel "
    "time above the social optimum for the same network. Capacity scales road and "
    "lot capacity; demand scales all trips; non-driving trip time scales the "
    "alternative's time."
)
