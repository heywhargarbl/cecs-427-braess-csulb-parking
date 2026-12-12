"""Load standard test networks to check the solver against published answers.

Owner: Validation role

Convert both into the same graph/demand format as network.load_network.

Source: Transportation Networks, Sioux Falls Benchmark
"""

import re
from pathlib import Path
import networkx as nx


def load_tntp(net_file, trips_file):

    """Load the TNTP network and traffic demand"""

    graph = nx.DiGraph()

    # Read the network file.
    for line in Path(net_file).read_text().splitlines():
        line = line.strip()

        if not line or line.startswith(("<", "~")):
            continue

        values = line.replace(";", "").split()

        if len(values) < 10:
            continue

        start, end = values[0], values[1]

        graph.add_edge(
            start,
            end,
            type="road",
            capacity=float(values[2]),
            t0=float(values[4]),
            # TNTP B -> our a, TNTP Power -> our b
            a=float(values[5]),
            b=float(values[6]),
            lot=None,
            price_group=None,
            scenario=None,
        )

    # Read the trips file.
    traffic_demand = []

    start_location = None

    for line in Path(trips_file).read_text().splitlines():
        line = line.strip()

        if not line or line.startswith("<"):
            continue

        if line.startswith("Origin"):

            start_location = line.split()[1]
            continue

        for end_location, volume in re.findall(
            r"(\d+)\s*:\s*([\d.]+)", line
        ):

            trips = float(volume)

            if start_location is not None and trips > 0:
                traffic_demand.append((start_location, end_location, trips))

    return graph, traffic_demand


def load_published_flows(flow_file):

    """Read the published equilibrium flows"""

    flows = {}

    for line in Path(flow_file).read_text().splitlines():
        values = line.split()

        if not values or values[0].lower() == "from":
            continue

        start, end = values[0], values[1]
        flows[(start, end)] = float(values[2])

    return flows