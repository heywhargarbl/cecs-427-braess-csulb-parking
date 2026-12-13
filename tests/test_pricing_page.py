"""Pricing page tests. Owner: App and visualization role"""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).parents[1] / "pages" / "2_Pricing.py")


def _run():
    app = AppTest.from_file(PAGE, default_timeout=120).run()
    assert not app.exception
    return app


def _slider(app, label):
    return [w for w in app.sidebar.slider if w.label == label][0]


def _table(app):
    return [d.value for d in app.dataframe if "Price ($)" in d.value.columns][0]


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
    assert _slider(app, "Overflow permit").value == pytest.approx(2.5)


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


def _button(app, label):
    return [b for b in app.button if b.label == label][0]


def _compare_table(app):
    tables = [d.value for d in app.dataframe if "Total travel time (hours)" in d.value.columns]
    return tables[0] if tables else None


def _apply(app):
    _button(app, "Apply the marginal-cost price and compare").click().run()
    assert not app.exception
    return app


def test_comparison_is_hidden_until_the_button_is_clicked():
    app = _run()

    assert not _button(app, "Apply the marginal-cost price and compare").disabled
    assert _compare_table(app) is None


def test_applying_marginal_cost_prices_sets_the_sliders():
    app = _apply(_run())

    campus = [w for w in app.sidebar.slider if w.label.startswith("Campus permit")][0]
    # the shared campus price from marginal_cost_prices(merge=...) at peak
    assert campus.value == pytest.approx(4.16, abs=0.01)
    assert _slider(app, "Overflow permit").value == pytest.approx(2.39, abs=0.05)


def test_comparison_shows_before_now_and_the_optimum():
    app = _run()
    # start unpriced: the real permit prices are already close to marginal cost,
    # so there is little to improve from the preset
    [w for w in app.sidebar.slider if w.label.startswith("Campus permit")][0].set_value(0.0)
    [w for w in app.sidebar.slider if w.label == "Overflow permit"][0].set_value(0.0)
    app.run()
    table = _compare_table(_apply(app))

    assert list(table[""]) == [
        "Before (your earlier prices)",
        "Now (current sliders)",
        "Social optimum (benchmark)",
    ]
    total = table["Total travel time (hours)"]
    before, now, optimum = total
    # the optimum is the floor, and marginal-cost prices get close to it
    assert optimum <= now
    assert now < before
    assert now == pytest.approx(optimum, rel=0.05)


def test_undo_restores_the_earlier_prices():
    app = _apply(_run())
    _button(app, "Undo").click().run()

    assert not app.exception
    campus = [w for w in app.sidebar.slider if w.label.startswith("Campus permit")][0]
    assert campus.value == pytest.approx(4.32)
    assert _slider(app, "Overflow permit").value == pytest.approx(2.5)
    assert _compare_table(app) is None


def test_metrics_match_the_main_page_at_peak_prices():
    # the main page gives 23.2 min and 63% driving for the peak preset
    values = {m.label: m.value for m in _run().metric}

    assert values["Share driving at the current prices"] == "63%"
    assert values["Average trip time at the current prices"] == "23.2 min"


def test_marginal_cost_prices_are_close_to_the_real_permit_prices_at_peak():
    app = _apply(_run())
    table = _compare_table(app)

    # the preset's $4.32 / $2.50 are already within 2% of the optimum
    before, now, optimum = table["Total travel time (hours)"]
    assert before == pytest.approx(optimum, rel=0.02)


def test_applying_twice_still_undoes_to_the_original_prices():
    app = _apply(_run())
    _apply(app)
    _button(app, "Undo").click().run()

    campus = [w for w in app.sidebar.slider if w.label.startswith("Campus permit")][0]
    assert campus.value == pytest.approx(4.32)


def test_warns_when_the_sweep_did_not_converge(monkeypatch):
    import pandas as pd

    import parking_net.analysis as analysis

    def fake_sweep(folder, sweep_prices, **kwargs):
        return pd.DataFrame(
            {
                "price": list(sweep_prices),
                "drive_share": 0.5,
                "mean_trip_time": 20.0,
                "converged": [p != 3.0 for p in sweep_prices],
            }
        )

    monkeypatch.setattr(analysis, "price_sweep", fake_sweep)
    st.cache_data.clear()
    app = _run()

    assert any("did not fully converge" in w.value for w in app.warning)
    st.cache_data.clear()


def test_no_convergence_warning_normally():
    assert not any("converge" in w.value for w in _run().warning)


def test_overflow_permit_is_disabled_when_the_lot_is_closed():
    app = _run()
    app.sidebar.selectbox[0].select("normal").run()

    overflow = _slider(app, "Overflow permit")
    assert overflow.disabled
    assert not [w for w in app.sidebar.slider if w.label.startswith("Campus")][0].disabled
    sweep_options = app.selectbox[0].options
    assert not any("Overflow" in o for o in sweep_options)


def test_marginal_cost_leaves_a_closed_overflow_price_alone():
    app = _run()
    app.sidebar.selectbox[0].select("normal").run()
    before = _slider(app, "Overflow permit").value
    app = _apply(app)

    assert _slider(app, "Overflow permit").value == before
    campus = [w for w in app.sidebar.slider if w.label.startswith("Campus permit")][0]
    assert campus.value != pytest.approx(4.32, abs=0.01)  # it did apply


def test_overflow_permit_is_enabled_at_peak():
    assert not _slider(_run(), "Overflow permit").disabled
