"""Page: walk through the textbook 4-node Braess example.

Owner: App and visualization role

TODO: build the graph with network.load_network("data/braess") once it exists.
"""

import networkx as nx
import streamlit as st

from parking_net.solver import solve
from parking_net.viz import draw_network


def braess_network(shortcut):
    """Same network as data/braess (Easley & Kleinberg, chapter 8)."""
    G = nx.DiGraph()
    for node, x, y in [("A", 0, 0), ("C", 1, 1), ("D", 1, -1), ("B", 2, 0)]:
        G.add_node(node, x=x, y=y)
    G.add_edge("A", "C", type="linear", t0=0, a=0.01)
    G.add_edge("C", "B", type="linear", t0=45, a=0)
    G.add_edge("A", "D", type="linear", t0=45, a=0)
    G.add_edge("D", "B", type="linear", t0=0, a=0.01)
    if shortcut:
        G.add_edge("C", "D", type="linear", t0=0, a=0)
    return G


@st.cache_data
def run(drivers, shortcut, mode="ue"):
    return solve(braess_network(shortcut), [("A", "B", drivers)], mode=mode)


st.title("Braess's paradox")
st.write(
    "Every driver goes from **A** to **B** and picks the fastest route for "
    "themselves. A→C and D→B get slower as more cars use them (cars ÷ 100 "
    "minutes). C→B and A→D always take 45 minutes. The shortcut C→D is free."
)

drivers = st.slider("Number of drivers", 1000, 8000, 4000, step=500)
shortcut = st.toggle("Open the C→D shortcut")

before = run(drivers, False)
after = run(drivers, True)
current = after if shortcut else before
optimum = run(drivers, shortcut, mode="so")
change = after.mean_trip_time - before.mean_trip_time

col1, col2, col3, col4 = st.columns(4)
col1.metric("Without shortcut", f"{before.mean_trip_time:.1f} min")
col2.metric(
    "With shortcut",
    f"{after.mean_trip_time:.1f} min",
    delta=f"{change:+.1f} min" if abs(change) >= 0.5 else None,
    delta_color="inverse",  # longer trips are bad, so show them in red
)
col3.metric(
    "Best possible now",
    f"{optimum.mean_trip_time:.1f} min",
    help="Social optimum: routes chosen to minimize everyone's total time.",
)
col4.metric(
    "Price of anarchy",
    f"{current.total_time / optimum.total_time:.2f}",
    help="Selfish total time ÷ best possible total time. 1.00 means no loss.",
)

# the same scale with and without the shortcut, so the colors are comparable
st.plotly_chart(
    draw_network(
        braess_network(shortcut),
        current,
        flow_max=drivers,
        delay_max=drivers / 100,
    )
)
st.caption(
    "Line width: number of drivers. Color: delay from traffic. "
    "Dashed: unused. Hover over the middle of a line for details."
)

if change >= 0.5:
    st.error(
        f"**Paradox:** adding a free road makes every trip {change:.0f} minutes "
        "longer. Cutting through C→D is the best choice for each driver, so they "
        "all pile onto A→C and D→B. Nobody can do better by switching back alone."
    )
elif change <= -0.5:
    st.success(
        f"With this little traffic the shortcut helps: trips are {-change:.0f} "
        "minutes shorter. Add more drivers to see that change."
    )
else:
    st.info("At this traffic level the shortcut makes no difference.")
