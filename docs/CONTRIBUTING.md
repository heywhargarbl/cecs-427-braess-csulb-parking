# Working on this repo

## Roles and the files each one owns

The owner leads a file; anyone can contribute through a pull request.

| Role | Files |
| --- | --- |
| Solver lead | `parking_net/solver.py`, `parking_net/frank_wolfe.py`, `tests/test_solver.py` |
| Validation | `parking_net/analysis.py`, `parking_net/benchmarks.py`, `scripts/run_experiments.py`, `tests/test_benchmarks.py`, `pages/3_Sensitivity.py` |
| Campus network | `parking_net/network.py`, `data/csulb/`, `data/braess/`, `tests/test_network.py` |
| Field data | `parking_net/calibration.py`, `data/measurements/`, `scripts/fit_measurements.py`, `tests/test_calibration.py` |
| App and visualization | `app.py`, `pages/1_Braess_paradox.py`, `pages/2_Pricing.py`, `parking_net/scenarios.py`, `parking_net/viz.py`, `tests/test_viz.py` |
| Report and presentation | `README.md`, report, slides, references |

## Suggested order

1. Campus network fills in `data/braess/` and writes `load_network`.
2. Solver lead writes `solve`; Validation writes the Braess tests alongside it.
3. Once the Braess tests pass, build `data/csulb/` and start the app.
4. Field data collects measurements and fits the search curves.
5. Validation runs experiments; Report and presentation turns them into the writeup.

## Git workflow

- Keep `main` working. Make a branch per task: `git checkout -b solver-msa`.
- Open a pull request and have one other member review it before merging.
- Run `uv run pytest -q` before pushing; GitHub Actions runs it on every push.
- Write commit messages that say what changed: "Add relative gap to solver".

## Everyone should be able to explain

- What the nodes and edges represent, including the search edge.
- What equilibrium means and why Braess's paradox happens.
- How the solver loop works and how we know it's correct.
- Where our data came from and what we estimated.
