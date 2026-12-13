# App test results

Scenarios run on the main page with the CSULB dataset (9-11 AM peak demand unless noted). All
numbers are what the app shows: the user equilibrium (what drivers actually do) against the social
optimum (the best possible), with no solver warnings. Screenshots are in `docs/screenshots/`.

| Scenario | Avg trip, equilibrium (min) | Avg trip, optimum (min) | Price of anarchy | Share driving | |
| --- | --- | --- | --- | --- | --- |
| Baseline: peak demand, nothing changed | 32.3 | 23.3 | 1.38 | 89% | [screenshot](screenshots/01-peak-baseline.png) |
| Normal day (preset, demand x0.8) | 21.9 | 20.8 | 1.05 | 65% | [screenshot](screenshots/02-normal-day.png) |
| Peak preset: Overflow Lot open, permits $4.32 and $2.50 | 23.2 | 22.9 | 1.01 | 63% | [screenshot](screenshots/03-peak-with-prices.png) |
| Pyramid Structure (PS1) closed | 33.5 | 25.9 | 1.29 | 68% | [screenshot](screenshots/04-pyramid-closed.png) |
| Connector road added | 32.3 | 23.3 | 1.39 | 89% | [screenshot](screenshots/05-connector-road.png) |
| Overflow Lot open | 30.8 | 22.9 | 1.35 | 94% | [screenshot](screenshots/06-overflow-lot-open.png) |
| Overflow Lot open + connector road | 32.3 | 22.8 | 1.41 | 96% | [screenshot](screenshots/07-overflow-plus-connector.png) |
| Overflow open, campus permit $2 | 26.4 | 22.9 | 1.16 | 85% |  |
| Overflow open, campus permit $4.32 | 23.6 | 22.9 | 1.03 | 65% |  |
| Overflow open, campus permit $8 | 35.0 | 22.9 | 1.53 | 7% | [screenshot](screenshots/08-campus-permit-8.png) |

The "Overflow open + campus permit" rows have no screenshot except $8; they are points on the pricing
page sweep (screenshots 09 and 10).

## What the runs show

- **Prices do most of the work.** With the Overflow Lot open and no prices, drivers spend 30.8 min
  against an optimum of 22.9 (price of anarchy 1.35). A $4.32 campus permit brings that to 23.6
  (1.03), so most of the gap is closed by pricing alone.
- **Price too high backfires.** At $8 only 7% drive and the average trip time is 35.0 min, worse than
  with no prices (30.8). The average includes the commuters who stop driving, whose trips take about
  35 min, so a price high enough to empty the lots makes the average worse.
- **A connector road alone changes nothing.** 32.3 min with and without it.
- **Connector plus Overflow Lot is the Braess case.** The Overflow Lot alone lowers the average to
  30.8 min. Adding the connector as well raises it to 32.3 min (+1.5), with more people driving (94%
  to 96%) and a higher price of anarchy (1.35 to 1.41). The connector carries traffic, and the average is slower for it.
- **Closing the Pyramid Structure** (the largest lot, 2,729 spaces) costs 1.2 min on average. Share
  driving falls from 89% to 68%, because the other lots fill up and more people choose the
  non-driving option.
- **The Overflow Lot helps a little** (-1.5 min) and pulls more people into driving (89% to 94%),
  the induced-demand effect.
- **Normal day** is faster than peak with the same prices, as expected, but the 0.8 demand factor is
  a placeholder until real counts are available.

## Marginal-cost prices (pricing page, screenshot 10)

At the peak preset the marginal-cost prices are $4.16 (campus permit) and $2.39 (Overflow permit).
Total travel time is 4,326 hours at the real permit prices ($4.32 and $2.50), 4,333 hours at the
marginal-cost prices and 4,267 hours at the social optimum. The real prices are already within
about 1.4% of the optimum, and the marginal-cost prices are 0.2% worse than them (1.5% above the optimum). Structures
and general lots share one permit, so their two marginal-cost prices are merged into one, and roads
stay free. Both sets of prices are far better than no prices, which leave total time 35% above the
optimum (5,750 hours).

## Notes and limits

- Fresh clone check: `git clone`, then `uv sync` (about 10 s) and `uv run pytest -q` pass (142
  tests), and the app starts with `uv run streamlit run app.py`.
- Search-time curves use synthetic measurements (see `data/README.md`), and the permit prices per
  trip are estimates from the semester pass price and a 4-day week.
- Results are for a single peak window (9-11 AM).
