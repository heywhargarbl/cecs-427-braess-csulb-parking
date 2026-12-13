"""Sensitivity page tests. Owner: Validation role"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).parents[1] / "pages" / "3_Sensitivity.py")


@pytest.fixture(scope="module")
def page():
    app = AppTest.from_file(PAGE, default_timeout=180).run()
    assert not app.exception
    return app


def _table(page):
    return page.dataframe[0].value.set_index("Setting")


def test_runs_one_row_per_setting(page):
    table = _table(page)

    assert len(table) == 9
    assert table.index[0] == "Base case"
    assert "Demand: 0.7x" in table.index
    assert "Value of time ($/min): 0.15" in table.index


def test_base_case_matches_the_main_page(page):
    base = _table(page).loc["Base case"]

    assert base["Connector adds (min)"] == pytest.approx(1.47, abs=0.02)
    assert base["Gap, no prices (%)"] == pytest.approx(34.7, abs=0.2)
    assert base["Gap, permit prices (%)"] == pytest.approx(1.4, abs=0.1)
    assert base["Share driving with prices (%)"] == 63


def test_summary_counts_the_settings_where_each_conclusion_holds(page):
    metrics = {m.label: m.value for m in page.metric}

    assert metrics["Connector road makes trips slower"] == "3 of 7 settings"
    assert metrics["Permit prices close the gap"] == "5 of 9 settings"


def test_prices_do_not_always_help(page):
    table = _table(page)

    # a cheap value of time makes a $4.32 permit far too expensive
    assert not table.loc["Value of time ($/min): 0.15", "Prices help"]
    assert table.loc["Value of time ($/min): 0.15", "Gap, permit prices (%)"] > 30
    assert table.loc["Value of time ($/min): 0.35", "Prices help"]


def test_connector_effect_is_fragile(page):
    table = _table(page)

    assert table.loc["Base case", "Connector hurts"]
    assert not table.loc["Lot and road capacity: 1.3x", "Connector hurts"]
    assert not table.loc["Demand: 0.7x", "Connector hurts"]


def test_no_convergence_warning(page):
    assert not page.warning


def test_value_of_time_rows_skip_the_connector_test(page):
    table = _table(page)

    assert table.loc["Value of time ($/min): 0.15", "Connector adds (min)"] != (
        table.loc["Value of time ($/min): 0.15", "Connector adds (min)"]
    )  # blank (NaN)
