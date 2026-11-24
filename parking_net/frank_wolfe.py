"""Frank-Wolfe equilibrium solver (stretch goal).

NOTE: This is optional for now, we can do this if we end up having the time
since I've read that this algorithm is a little complicated

Owner: Solver lead (optional)

Reference: Sheffi (1985), sections 4.3 and 5.2 (convex combinations method).

TODO: same inputs and outputs as solver.solve, but choose each step size with a
line search instead of 1/k. Compare its speed against MSA in the report.
"""


def solve_frank_wolfe(G, demand, **kwargs):
    raise NotImplementedError
