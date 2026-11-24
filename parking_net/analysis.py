"""Experiments for the Testing and Results section of the report.

Owner: Validation role

TODO:
- braess_check: solve with and without a scenario edge, compare average trip time
- price_sweep: solve across a range of parking prices, record share driving and
  average trip time
- sensitivity: repeat key results with capacity +/-30%, low/medium/high demand,
  and several value-of-time settings; report which conclusions still hold
"""


def braess_check(folder, scenario, **kwargs):
    raise NotImplementedError


def price_sweep(folder, prices, **kwargs):
    raise NotImplementedError


def sensitivity(folder, **kwargs):
    raise NotImplementedError
