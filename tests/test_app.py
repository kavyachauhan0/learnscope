from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_renders_and_filters_without_metric_errors():
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    assert len(app.tabs) == 4
    assert app.metric[0].value == "24"
    selector = next(box for box in app.selectbox if box.label == "Dataset")
    selector.select("Fitness check-ins").run()
    assert not app.exception
    assert app.metric[0].value == "36"
    app.date_input[0].set_value((date(2026, 1, 5), date(2026, 2, 8)))
    app.button[0].click().run()
    assert not app.exception
    assert any("differ from the published sample snapshot" in notice.value for notice in app.info)
    selector = next(box for box in app.selectbox if box.label == "Dataset")
    selector.select("Upload my CSV").run()
    assert not app.exception
    assert not app.metric
