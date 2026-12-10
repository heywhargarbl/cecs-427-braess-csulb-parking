"""Braess demo page tests. Owner: App and visualization role"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).parents[1] / "pages" / "1_Braess_paradox.py")


def _run(drivers=4000, shortcut=False):
    app = AppTest.from_file(PAGE, default_timeout=30).run()
    app.slider[0].set_value(drivers)
    app.toggle[0].set_value(shortcut)
    app.run()
    assert not app.exception
    return app


def _values(app):
    return {m.label: m.value for m in app.metric}


def test_textbook_numbers():
    values = _values(_run(shortcut=True))
    assert values["Without shortcut"] == "65.0 min"
    assert values["With shortcut"] == "80.0 min"
    assert values["Best possible now"] == "64.7 min"
    assert values["Price of anarchy"] == "1.24"


def test_no_loss_without_shortcut():
    assert _values(_run(shortcut=False))["Price of anarchy"] == "1.00"


@pytest.mark.parametrize(
    "drivers, kind", [(2000, "success"), (3000, "info"), (6000, "error")]
)
def test_message_matches_effect_of_shortcut(drivers, kind):
    app = _run(drivers=drivers)
    shown = {name for name in ("success", "info", "error") if len(getattr(app, name))}
    assert shown == {kind}
