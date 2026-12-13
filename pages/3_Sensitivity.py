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

from parking_net.analysis import conclusions

FOLDER = Path(__file__).parents[1] / "data" / "csulb"
CONNECTOR_MIN = 0.1  # minutes of extra trip time that count as "hurts"
PRICES_HELP = 0.5  # prices help if they cut the gap to at most this share

# display name for each setting in analysis.SETTINGS
LABELS = {
    "capacity": "Lot and road capacity",
    "demand": "Demand",
    "vot": "Value of time ($/min)",
    "alt": "Non-driving trip time",
}


@st.cache_data
def load_conclusions():
    return conclusions(FOLDER)


def setting_name(setting, value):
    if pd.isna(setting):
        return "Base case"
    return f"{LABELS[setting]}: {value:g}" + ("x" if setting != "vot" else "")


st.title("Sensitivity analysis")
st.write(
    "Several inputs are estimates, so we change one at a time and re-test the two "
    "main findings at the peak with the Overflow Lot open."
)

rows = []
for r in load_conclusions().to_dict("records"):
    connector = None if pd.isna(r["connector"]) else r["connector"]
    rows.append(
        {
            "Setting": setting_name(r["setting"], r["value"]),
            "Connector adds (min)": None if connector is None else round(connector, 2),
            "Gap, no prices (%)": round(r["gap_none"], 1),
            "Gap, permit prices (%)": round(r["gap_priced"], 1),
            "Share driving with prices (%)": round(r["share_priced"]),
            "Connector hurts": (
                None if connector is None else connector > CONNECTOR_MIN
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
