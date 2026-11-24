# CSULB Parking Network and Braess's Paradox

We model how CSULB drivers choose roads and parking structures, compute the 
equilibrium where no driver can do better by switching, and test whether adding 
roads, adding lots, or lowering parking prices can make average commutes worse.

# Problem

Students each pick the parking option that looks best for them, and every extra 
car makes that option worse for everyone else. Campus parking guidance already 
warns drivers against circling full lots when spaces exist nearby. That gap 
between selfish choices and the best outcome for everyone is a network problem, 
and Braess's paradox says adding capacity can widen it.

## Hypotheses

1. **Braess (fixed demand)**: with the number of drivers held fixed, adding certain roads or lot connections can raise average travel time, because selfish route choices shift to a worse pattern.
2. **Induced demand (price-sensitive demand)**: lowering parking prices or adding capacity draws commuters away from alternative transit, or the Overflow Lot. The extra cars can raise average drive time, so more parking alone may not fix commutes. This follows Donald Shoup's work on underpriced parking and Duranton and Turner's "fundamental law of road congestion".

# Network Model

- **Nodes**: campus entrances (origins), road junctions, each lot or structure as an entry node, plus a parked node, and destination buildings (e.g. ECS, VEC, library, etc.)
- **Directed edges, four types**:
  - Road: congestion cost, Bureau of Public Roads formula $$t(x) = t_0 \left( 1 + \alpha \left( \frac{x}{c} \right)^{\beta} \right)$$
  - Search: inside each lot, a steeper cost as it fills
  - Walk: fixed time from lot to building
  - Shuttle: fixed ride plus wait time, for the off-campus Overflow Lot
- **Demand**: commuters from each origin to each building. Each commuter can drive or take an alternative edge (bus, carpool, bike) witha fixed cost, so the number of drivers responds to parking cost. Price convert to minutes with a value-of-time assumption (e.g. figure cost of parking pass convert to mins)
- **Size**: about 20-40 nodes covering the structures, major G lots and the Overflow Lot

# Algorithms

1. **User Equilibrium**: with the Method of Successive Averages (MSA) using NetworkX shortest paths each iteration. Alternative-mode edges are included, so the solver finds how many people drive along their routes.
2. **Social optimum**: with the same loop on marginal costs. This also gives the marginal-cost parking price that moves the equilibrium towards the optimum.
3. **Price of anarchy** = equilibrium total time / optimal total time.
4. **Braess check**: add or remove an edge, re-solve, compare total time.

# Data

- Walk times from mapping tools and our own timing
- Lot capacities from public Parking and Transportation Services Information or our own estimates
- Search times measrued by team members at peak hours (about 9-11 AM) over a one to two week period used to fit the search-cost curves
- Demand split by entrance and destination as stated assumptions, adjustable in the application
- Solver validation on the textbook 4-node Braess network and the Sioux Falls benchmark (24 nodes, 76 links) from the TransportationNetworks repository

# Application features
- Streamlit app with a PyVis or Plotly graph; edge thickness shows flow, color shows congestion.
- Sliders for total demand and lot capacity.
- Scenario toggles: add a connector road, close the Pyramid structure (as happens in summer), open the Overflow Lot.
- Parking price slider per lot, plus a price sweep chart showing the share of commuters who drive and the average drive time as price falls. A button applies the marginal-cost price for comparison.
- Results panel: average travel time, price of anarchy, before/after comparison.

# Testing

1. Unit tests (pytest) on the 4-node Braess network, where the equilibrium is known by hand
2. Match the published Sioux Falls equilibrium with a small tolerance
3. Sensitivity analysis on the CSULB model: ±30% capacity, low/medium/high demand, and several value-of-time and alternative-cost settings, reporting which conclusions hold.

# Limitations
- Static model: ignores arrival-time rushes before popular class times
- Lots have hard limits, the model uses a smooth, steep cost instead
- Assumes drivers know current conditions perfectly
- Cmapus data is estimated, so results are going to be what-if comparisons and will not be predictions. No data that exists showsing how many students would switch modes at each price, so pricing results show what can happen under our assumptions, not what would happen at CSULB.

# Six-person roles

| Member | Role | Main work |
| --- | --- | --- |
| | Solver lead | MSA equilibrium, social optimum, price of anarchy |
| | Validation | Braess and Sioux Falls tests, pytest suite |
| | Campus network | Build nodes.csv, edges.csv, demand.csv from the map |
| | Field data | Organize timing and capacity measurements, fit cost curves |
| | App and visualization | Streamlit UI, graph rendering, scenario toggles |
| | Report and presentation | Report draft, slides, README, references; everyone contributes a section |
