"""Draw a network and its traffic as a Plotly figure.

Owner: App and visualization role

Usage:
    fig = draw_network(G, solve(G, demand))
    st.plotly_chart(fig)
"""

import math

import networkx as nx
import plotly.graph_objects as go
from plotly.colors import sample_colorscale

from parking_net.network import edge_time

# green (no delay) -> yellow -> red (most delay)
COLORSCALE = [[0.0, "#2e9e5b"], [0.5, "#e8b30c"], [1.0, "#d7352a"]]
IDLE_COLOR = "#9aa0a6"
MIN_WIDTH, MAX_WIDTH = 1.5, 10.0
# flows below this are treated as unused (MSA leaves tiny leftovers)
IDLE_SHARE = 0.005


def node_positions(G):
    """{node: (x, y)} from the node attributes, or an automatic layout.

    The automatic layout is used if any node is missing x or y.
    """
    pos = {}
    for node, data in G.nodes(data=True):
        x, y = data.get("x"), data.get("y")
        if x is None or y is None or not (math.isfinite(x) and math.isfinite(y)):
            layout = nx.spring_layout(G, seed=0)
            return {n: (float(p[0]), float(p[1])) for n, p in layout.items()}
        pos[node] = (float(x), float(y))
    return pos


def edge_delay(G, result):
    """{(u, v): minutes of delay caused by traffic} on each edge."""
    return {
        (u, v): max(result.edge_times[(u, v)] - edge_time(data, 0), 0.0)
        for u, v, data in G.edges(data=True)
    }


def _endpoints(G, pos, u, v, spread):
    """Where to draw edge u->v. Two-way roads are shifted apart."""
    (x0, y0), (x1, y1) = pos[u], pos[v]
    length = math.hypot(x1 - x0, y1 - y0)
    if u != v and G.has_edge(v, u) and length > 0:
        # move to the right of the direction of travel
        dx = (y1 - y0) / length * spread
        dy = -(x1 - x0) / length * spread
        x0, y0, x1, y1 = x0 + dx, y0 + dy, x1 + dx, y1 + dy
    return x0, y0, x1, y1


def draw_network(G, result=None, pos=None, flow_max=None, delay_max=None, title=None):
    """Plotly figure of the network.

    Args:
        G: DiGraph. Node attributes `x`, `y` and `label` are used if present.
        result: SolveResult from solver.solve. Without it only the roads are drawn.
        pos: {node: (x, y)} to override the node positions.
        flow_max, delay_max: values that get the widest line and the reddest
            color. Pass the same numbers to two figures to compare them fairly.
            Default: the largest value in this result.
        title: figure title.

    Edge width shows flow, edge color shows delay from traffic. Edges nobody
    uses are dashed grey.
    """
    pos = pos or node_positions(G)
    xs = [x for x, _ in pos.values()]
    ys = [y for _, y in pos.values()]
    spread = 0.012 * max(max(xs, default=0) - min(xs, default=0),
                         max(ys, default=0) - min(ys, default=0), 1e-9)

    delays = edge_delay(G, result) if result else {}
    if result:
        flow_max = flow_max or max(result.flows.values(), default=0) or 1.0
        delay_max = delay_max or max(delays.values(), default=0) or 1.0

    fig = go.Figure()
    mid_x, mid_y, hover = [], [], []

    for u, v in G.edges:
        x0, y0, x1, y1 = _endpoints(G, pos, u, v, spread)
        name = f"{G.nodes[u].get('label', u)} → {G.nodes[v].get('label', v)}"

        color, width, dash = IDLE_COLOR, MIN_WIDTH, "solid"
        text = name
        if result:
            flow = result.flows[(u, v)]
            text = (
                f"{name}<br>{flow:,.0f} drivers"
                f"<br>{result.edge_times[(u, v)]:.1f} min"
                f" ({delays[(u, v)]:.1f} min delay)"
            )
            if flow < IDLE_SHARE * flow_max:
                dash = "dash"
            else:
                share = min(flow / flow_max, 1.0)
                width = MIN_WIDTH + (MAX_WIDTH - MIN_WIDTH) * share
                color = sample_colorscale(
                    COLORSCALE, [min(delays[(u, v)] / delay_max, 1.0)]
                )[0]

        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[y0, y1], mode="lines", name=name,
            line=dict(color=color, width=width, dash=dash),
            hoverinfo="skip", showlegend=False,
        ))
        # arrowhead 60% of the way along, to show direction
        fig.add_annotation(
            x=x0 + 0.62 * (x1 - x0), y=y0 + 0.62 * (y1 - y0),
            ax=x0 + 0.55 * (x1 - x0), ay=y0 + 0.55 * (y1 - y0),
            xref="x", yref="y", axref="x", ayref="y", text="",
            showarrow=True, arrowhead=2, arrowsize=1,
            arrowwidth=max(width * 0.6, 1.5), arrowcolor=color,
        )
        mid_x.append((x0 + x1) / 2)
        mid_y.append((y0 + y1) / 2)
        hover.append(text)

    # lines only respond to the mouse at their ends, so hover on midpoints
    fig.add_trace(go.Scatter(
        x=mid_x, y=mid_y, mode="markers", name="edges",
        marker=dict(size=16, opacity=0), hovertext=hover, hoverinfo="text",
        showlegend=False,
    ))

    labels = [str(G.nodes[n].get("label", n)) for n in G.nodes]
    marker = dict(size=26, color="#ffffff", line=dict(color="#333333", width=2))
    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in G.nodes], y=[pos[n][1] for n in G.nodes],
        mode="markers+text", name="nodes", marker=marker,
        # labels go outward: below for the lower half, above for the rest
        text=labels, textfont=dict(size=14),
        textposition=[
            "bottom center" if pos[n][1] < (min(ys) + max(ys)) / 2 else "top center"
            for n in G.nodes
        ],
        hovertext=labels, hoverinfo="text", showlegend=False,
    ))

    if result:
        # invisible trace that only draws the color bar
        fig.add_trace(go.Scatter(
            x=[None], y=[None], mode="markers", name="delay scale",
            marker=dict(
                colorscale=COLORSCALE, cmin=0, cmax=delay_max, color=[0],
                showscale=True, colorbar=dict(title="Delay (min)"),
            ),
            hoverinfo="skip", showlegend=False,
        ))

    fig.update_layout(
        title=title,
        margin=dict(l=20, r=20, t=50 if title else 20, b=20),
        height=500,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )
    return fig
