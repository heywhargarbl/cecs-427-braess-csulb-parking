"""Benchmark tests. Owner: Validation role 

Validate the solver against the published Sioux Falls equilibrium.
"""

from pathlib import Path
from parking_net.benchmarks import load_tntp, load_published_flows
from parking_net.solver import solve


DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "sioux_falls"

def test_sioux_falls_loader():

    graph, traffic_demand = load_tntp(
        DATA_PATH / "SiouxFalls_net.tntp",
        DATA_PATH / "SiouxFalls_trips.tntp",
    )

    flows = load_published_flows(
        DATA_PATH / "SiouxFalls_flow.tntp"
    )

    assert graph.number_of_nodes() == 24
    assert graph.number_of_edges() == 76
    assert sum(trips for _, _, trips in traffic_demand) == 360600
    assert len(flows) == 76
    assert set(graph.edges()) == set(flows)


def test_sioux_falls_equilibrium():

    graph, traffic_demand = load_tntp(
        DATA_PATH / "SiouxFalls_net.tntp",
        DATA_PATH / "SiouxFalls_trips.tntp",
    )

    published_flows = load_published_flows(
        DATA_PATH / "SiouxFalls_flow.tntp"
    )

    result = solve(graph, traffic_demand, mode="ue")

    error = sum(
        abs(result.flows[edge] - published_flows[edge])
        for edge in published_flows
    )

    flow_error = error / sum(published_flows.values())

    assert flow_error < 0.01
    assert result.converged, f"stopped at max_iter with gap={result.gap:.2e}"