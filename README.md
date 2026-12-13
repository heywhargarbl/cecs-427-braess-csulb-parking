# CSULB Parking Network
We model how CSULB drivers choose roads and parking structures, compute the 
equilibrium where no driver can do better by switching, and test whether adding 
roads, adding lots, or lowering parking prices can make average commutes worse.

## Hypotheses

1. **Braess's paradox**: with demand fixed, adding certain roads or lot connections can increase average travel time.
2. **Induced demand / pricing**: cheaper parking draws more drivers, which can raise the average trip time; the right price moves the equilibrium towards the optimum.

## How to install and run

This repo uses [uv](https://docs.astral.sh/uv/) to manage Python and packages.
Deps are listed in `pyproject.toml` and pinned in `uv.lock`.

```bash
# install uv once https://docs.astral.sh/uv/getting-started/installation/
uv sync                        # creates .venv with the pinned packages
uv run streamlit run app.py
```

Adding a package: `uv add <package>` (or `uv add --dev <package>` for dev tools),
then commit the updated `pyproject.toml` and `uv.lock`.

## Using the app

Start it with `uv run streamlit run app.py` and open the address it prints (usually
http://localhost:8501). Use the pages in the left menu.

1. **Main page.** Pick a **Preset** (peak, normal) or set things yourself in the sidebar: demand level,
   **Scenarios** (Overflow Lot open, connector road added), **Closed lots**, lot capacities and the
   parking prices. The numbers at the top compare the equilibrium (what drivers do) with the
   social optimum; **Before and after** compares against the unchanged peak. In the map, line
   width is the number of cars and color is delay.
2. **Braess paradox page.** A small example network where adding a free road makes every trip slower.
3. **Pricing page.** Choose the permit to sweep and watch share driving and average trip time change
   with its price. **Apply the marginal-cost price and compare** sets the sliders to the prices that
   charge each driver the delay they cause, and shows before, now and the social optimum. **Undo**
   restores your prices.
4. **Sensitivity page.** Not built yet (placeholder).

Tested scenarios, numbers and screenshots are in [docs/results.md](docs/results.md).

## Run the tests

```bash
uv run pytest -q
```

TODO: Target results for the test suite (WIP). Remove this once tests are written.

| Test | Expected |
| --- | --- |
| Braess network, no shortcut | 65.0 min per driver |
| Braess network, free A→B shortcut | 80.0 min per driver |
| Braess social optimum with shortcut | 64.69 min (500 drivers use the shortcut), price of anarchy 1.237 |
| Search-cost curve | 1.5 min empty, 30 min at capacity |
| Drive-or-alternative choice | driving cost settles at the alternative's cost |

## Project layout

```
app.py                      Streamlit main page
pages/                      extra app pages (Braess demo, pricing, sensitivity)
parking_net/
    network.py              load CSVs, edge cost functions
    solver.py               equilibrium solver (MSA), social optimum, price of anarchy
    frank_wolfe.py          stretch goal: Frank-Wolfe solver
    scenarios.py            demand presets and named scenarios
    analysis.py             Braess check, price sweep, sensitivity analysis
    benchmarks.py           Sioux Falls loader
    calibration.py          fit parameters from field measurements
scripts/                    command-line experiment and calibration runs
data/                       datasets and raw measurements (format in data/README.md)
results/                    generated tables and charts (not committed)
tests/                      pytest tests
docs/CONTRIBUTING.md        roles, file ownership, and git workflow
```

## Data
> TODO: describe the datasets and which values are measured, official or estimated.

## Team Contributions

| Member | Role | Main contributions |
| --- | --- | --- |
| | Solver lead | |
| | Validation | |
| | Campus network | |
| | Field data | |
| Liza Grande | App and visualization | Streamlit UI, network graph rendering, scenario toggles (`app.py`, `pages/1_Braess_paradox.py`, `pages/2_Pricing.py`, `parking_net/scenarios.py`) |
| | Report and presentation | |

## References
1. Easley, D., & Kleinberg, J. (2010). *Networks, Crowds, and Markets: Reasoning about a Highly Connected World*. Cambridge University Press. Chapter 8.
