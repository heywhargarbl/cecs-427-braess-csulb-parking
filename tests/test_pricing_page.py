"""Pricing page tests. Owner: App and visualization role"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).parents[1] / "pages" / "2_Pricing.py")


def _run():
    app = AppTest.from_file(PAGE, default_timeout=120).run()
    assert not app.exception
    return app


def _slider(app, label):
    return [w for w in app.sidebar.slider if w.label == label][0]


def _table(app):
    return app.dataframe[0].value


def test_page_loads_with_chart_and_metrics():
    app = _run()

    assert len(app.get("plotly_chart")) == 1
    labels = {m.label for m in app.metric}
    assert labels == {
        "Share driving at the current prices",
        "Average trip time at the current prices",
    }


def test_structures_and_general_lots_share_one_permit_price():
    app = _run()
    labels = [w.label for w in app.sidebar.slider]

    assert sum(label.startswith("Campus permit") for label in labels) == 1
    assert "structure" not in labels and "general" not in labels
    assert "Overflow permit" in labels


def test_peak_preset_prices_are_the_starting_values():
    app = _run()

    campus = [w for w in app.sidebar.slider if w.label.startswith("Campus permit")][0]
    assert campus.value == pytest.approx(4.32, abs=0.25)
    assert _slider(app, "Overflow permit").value == pytest.approx(7.5)


def test_sweep_table_covers_zero_to_fifteen_dollars():
    table = _table(_run())

    assert table["Price ($)"].iloc[0] == 0
    assert table["Price ($)"].iloc[-1] == 15
    assert len(table) == 31


def test_higher_price_lowers_share_driving():
    table = _table(_run())
    share = table["Share driving (%)"]

    assert share.iloc[0] > share.iloc[-1]
    assert share.is_monotonic_decreasing


def test_sweeping_overflow_alone_changes_less_than_the_campus_permit():
    app = _run()
    campus = _table(app)["Share driving (%)"]
    app.selectbox[0].set_value("overflow").run()  # sweep the Overflow permit instead

    assert not app.exception
    overflow = _table(app)["Share driving (%)"]
    assert campus.max() - campus.min() > overflow.max() - overflow.min()


def test_marginal_cost_button_is_disabled_until_13_lands():
    app = _run()

    assert app.button[0].disabled


def test_metrics_match_the_main_page_at_peak_prices():
    # the main page gives 23.6 min and 58% driving for the peak preset
    values = {m.label: m.value for m in _run().metric}

    assert values["Share driving at the current prices"] == "58%"
    assert values["Average trip time at the current prices"] == "23.6 min"
