"""Load standard test networks to check the solver against published answers.

Owner: Validation role

TODO:
- read the Sioux Falls network (TNTP format) from data/sioux_falls/
- read its published equilibrium flows
- convert both into the same graph/demand format as network.load_network
"""


def load_tntp(net_file, trips_file):
    raise NotImplementedError


def load_published_flows(flow_file):
    raise NotImplementedError
