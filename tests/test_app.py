import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_renders_and_filters_without_metric_errors():
    metadata = json.loads((ROOT / "demo" / "metadata.json").read_text())
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    assert len(app.tabs) == 3
    assert len(app.get("plotly_chart")) == 9
    assert app.metric[0].value == f"{metadata['summary']['enrolled_learners']:,}"

    # One selected week has no within-selection transition; never report a fake zero rate.
    app.slider[0].set_value((1, 1)).run()
    assert not app.exception
    assert app.metric[2].value == "—"
    assert "Select at least two weeks" in " ".join(caption.value for caption in app.caption)

    sql_selector = next(box for box in app.selectbox if box.label == "Inspect the actual SQL model")
    sql_selector.select("cohort_retention").run()
    assert not app.exception
    assert any("first observed active teaching week" in block.value.lower() for block in app.code)

    demo_button = next(
        button for button in app.button if button.label == "Run synthetic contract demonstration"
    )
    demo_button.click().run()
    assert not app.exception
    assert "contract failures" in app.error[0].value
