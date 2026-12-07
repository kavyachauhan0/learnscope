import io
import json
import zipfile
from datetime import date, timedelta

import pandas as pd
import pytest

from learnscope.activity import ROOT, analyse, export_pack, read_csv
from learnscope.bi import tableau_url

EXPECTED = json.loads((ROOT / "samples/expected_metrics.json").read_text())


def sample(name="learning_activity.csv"):
    spec = EXPECTED[name]
    mapping = spec["column_mapping"]
    frame = read_csv((ROOT / "samples" / name).read_bytes())
    start = date.fromisoformat(spec["observation_start_utc"][:10])
    end = date.fromisoformat(spec["observation_end_exclusive_utc"][:10]) - timedelta(days=1)
    return frame, mapping, start, end


@pytest.mark.parametrize("name", list(EXPECTED))
def test_all_samples_match_independent_reference(name):
    frame, mapping, start, end = sample(name)
    result = analyse(
        frame, mapping["user_id"], mapping["timestamp"], mapping["activity_type"], start, end
    )
    spec = EXPECTED[name]
    assert result["observed_users"] == spec["distinct_observed_users"]
    assert result["event_count"] == spec["event_rows"]
    assert result["reports"]["weekly_activity"].active_users.tolist() == [
        r["active_users"] for r in spec["weekly"]
    ]
    assert result["reports"]["weekly_retention"].retention_rate.tolist() == pytest.approx(
        [r["retention_rate"] for r in spec["weekly_retention"]]
    )
    for record, expected in zip(
        result["reports"]["weekly_movements"].to_dict("records"), spec["weekly"][1:]
    ):
        for key in ["stayed", "paused", "first_active", "resumed"]:
            assert record[key] == expected["movements_from_previous_week"][key]


@pytest.mark.parametrize(
    "fault", ["missing_id", "bad_time", "duplicate", "same_columns", "short_period"]
)
def test_invalid_upload_is_rejected(fault):
    frame, mapping, start, end = sample()
    user, timestamp = mapping["user_id"], mapping["timestamp"]
    if fault == "missing_id":
        frame.loc[0, user] = None
    elif fault == "bad_time":
        frame.loc[0, timestamp] = "05/06/2026"
    elif fault == "duplicate":
        frame = pd.concat([frame, frame.iloc[:1]], ignore_index=True)
    elif fault == "same_columns":
        timestamp = user
    else:
        end = start + timedelta(days=5)
    with pytest.raises(ValueError):
        analyse(frame, user, timestamp, mapping["activity_type"], start, end)


def test_export_aggregates_exclude_user_ids_and_protect_formulas():
    frame, mapping, start, end = sample()
    frame.loc[0, mapping["activity_type"]] = "=1+1"
    result = analyse(
        frame, mapping["user_id"], mapping["timestamp"], mapping["activity_type"], start, end
    )
    with zipfile.ZipFile(io.BytesIO(export_pack(result, "test"))) as archive:
        assert len(archive.namelist()) == 5
        for name in archive.namelist():
            text = archive.read(name).decode()
            assert "STU001" not in text
        assert "'=1+1" in archive.read("resource_activity.csv").decode()


@pytest.mark.parametrize(
    "url",
    [
        "http://public.tableau.com/views/a/b",
        "https://evil.test/views/a/b",
        "https://public.tableau.com.evil.test/views/a/b",
    ],
)
def test_bi_rejects_other_hosts(url):
    with pytest.raises(ValueError):
        tableau_url(url)


def test_bi_accepts_published_public_view():
    assert tableau_url("https://public.tableau.com/views/Workbook/Dashboard") == (
        "https://public.tableau.com/views/Workbook/Dashboard?:showVizHome=no&:embed=true"
    )
