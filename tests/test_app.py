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
    selector = next(box for box in app.selectbox if box.label == "Dataset")
    selector.select("Upload my CSV").run()
    assert not app.exception
    assert not app.metric
