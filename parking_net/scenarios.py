"""Named scenarios and demand presets.

Owner: App and visualization role (with Campus network)

TODO:
- define presets such as "peak (first weeks of semester)" and "normal"
  (demand level, whether the Overflow Lot is open, prices)
- list the scenario edges available in a dataset (new connector road, closures)
- a helper that scales demand by a factor
"""

PRESETS = {
    # "peak": {...},
    # "normal": {...},
}


def scale_demand(demand, factor):
    raise NotImplementedError


def list_scenarios(folder):
    raise NotImplementedError
