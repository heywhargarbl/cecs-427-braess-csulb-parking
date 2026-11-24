"""Traffic equilibrium solver using method of successive averages (MSA)"""
"""Traffic equilibrium solver.

Owner: Solver lead

Reference: Sheffi (1985), section 1.3 (equilibrium), 3.4-3.5 (system optimum),
12.2 (Method of Successive Averages). See the proposal doc's references.
"""


def solve(G, demand, mode="ue", prices=None, value_of_time=0.25,
          max_iter=1000, tol=1e-4):
    """Find the user equilibrium (mode="ue") or social optimum (mode="so").

    Args:
        G, demand: from network.load_network
        mode: "ue" uses each edge's own cost; "so" uses marginal cost
        prices: parking price per lot group in dollars
        value_of_time: dollars per minute, to turn prices into minutes

    Returns:
        A result object with at least: flow on each edge, time on each edge,
        total travel time, average trip time, share of trips that drive,
        number of iterations, final gap.

    TODO (Method of Successive Averages):
    1. start with zero flow on every edge
    2. set each edge's weight to its current cost
    3. send every trip on its current shortest path -> target flows
    4. move flows a step of 1/k toward the target
    5. stop when the relative gap is below tol
    """
    raise NotImplementedError


def relative_gap(G, demand, flows):
    """(total cost now - total cost if everyone used a shortest path) / total cost now.

    TODO: implement; 0 means a perfect equilibrium.
    """
    raise NotImplementedError


def price_of_anarchy(G, demand, **kwargs):
    """Total time at equilibrium divided by total time at the social optimum.

    TODO: implement using solve(..., mode="ue") and solve(..., mode="so").
    """
    raise NotImplementedError
