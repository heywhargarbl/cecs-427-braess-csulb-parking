"""Main page tests. Owner: App and visualization role"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parents[1] / "app.py")


def _run():
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    return app


def _metrics(app):
    return {m.label: m.value for m in app.metric}


def _pick(app, label, value):
    [w for w in app.sidebar.selectbox if w.label == label][0].set_value(value)
    app.run()
    assert not app.exception
    return app


def test_default_page_shows_headline_numbers():
    values = _metrics(_run())

    assert values["Average trip time (equilibrium)"].endswith("min")
    assert values["Average trip time (optimum)"].endswith("min")
    assert float(values["Price of anarchy"]) >= 1.0
    assert values["Share driving"].endswith("%")


def test_default_inputs_match_before():
    values = _metrics(_run())

    # nothing changed, so now == before
    assert values["Before: average trip time"] == values["Now: average trip time"]


def test_lot_table_lists_open_lots():
    app = _run()

    lots = set(app.dataframe[0].value["Lot"])
    assert {"PS1", "PS2", "PS3", "G11", "GNW", "GW", "GE"} <= lots


def test_peak_preset_fills_inputs():
    app = _pick(_run(), "Preset", "peak")

    assert [w for w in app.sidebar.multiselect if w.label == "Scenarios"][0].value == [
        "overflow"
    ]
    assert [w for w in app.sidebar.slider if w.label == "Demand level"][0].value == 1.0
    campus = [w for w in app.sidebar.slider if w.label.startswith("Campus permit")][0]
    overflow = [w for w in app.sidebar.slider if w.label == "Overflow permit"][0]
    assert campus.value == pytest.approx(4.32)
    assert overflow.value == pytest.approx(2.5)


def test_price_lowers_share_driving():
    app = _run()
    before = _metrics(app)["Share driving"]
    [w for w in app.sidebar.slider if w.label.startswith("Campus permit")][0].set_value(10.0)
    app.run()

    assert not app.exception
    assert int(_metrics(app)["Share driving"].rstrip("%")) < int(before.rstrip("%"))


def test_closing_every_lot_sends_everyone_to_the_alternative():
    app = _run()
    closed = [w for w in app.sidebar.multiselect if w.label == "Closed lots"][0]
    closed.set_value(list(closed.options))
    app.run()

    assert not app.exception
    assert len(app.error) == 0
    assert _metrics(app)["Share driving"] == "0%"


def test_no_path_shows_friendly_message(monkeypatch):
    import networkx as nx
    import streamlit as st

    import parking_net.solver

    st.cache_data.clear()  # earlier tests cached the real solve results

    def no_path(*args, **kwargs):
        raise nx.NetworkXNoPath("no path from 'A' to 'B' (closed lot?)")

    monkeypatch.setattr(parking_net.solver, "solve", no_path)
    app = AppTest.from_file(APP, default_timeout=60).run()

    assert not app.exception
    assert len(app.error) == 1
    assert "no way to reach" in app.error[0].value
    assert len(app.metric) == 0


def test_braess_dataset_has_no_lot_table_or_drive_share():
    app = _pick(_run(), "Dataset", "braess")

    assert _metrics(app)["Share driving"] == "n/a"
    assert len(app.dataframe) == 0
    assert "no parking lots" in app.info[0].value


def test_structures_and_general_lots_share_one_permit_price():
    app = _run()
    labels = [w.label for w in app.sidebar.slider]

    assert sum(label.startswith("Campus permit") for label in labels) == 1
    assert "structure" not in labels and "general" not in labels
    assert "Overflow permit" in labels
