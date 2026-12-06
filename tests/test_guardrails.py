import json
import zipfile

import pandas as pd
import pytest

from learnscope.analytics import load_bundle, selected_weeks
from learnscope.contracts import ContractError
from learnscope.data import select_offering
from learnscope.guardrails import REPORT_FILES, read_snapshot, write_manifest
from learnscope.pipeline import run
from learnscope.statistics import outcome_statistics, wilson_interval


@pytest.fixture
def reports(tmp_path, archive):
    output = tmp_path / "reports"
    run(archive, output, "BBB", "2014J", "sql")
    return output


def test_modified_report_is_rejected(reports):
    with (reports / "weekly_engagement.csv").open("a") as handle:
        handle.write("\ncorrupt data")
    with pytest.raises(ValueError, match="integrity check failed"):
        load_bundle(reports)


def test_unrelated_csv_is_never_in_validated_download_snapshot(reports):
    (reports / "private-notes.csv").write_text("unrelated data")
    bundle = load_bundle(reports)
    assert set(bundle["_snapshot"]) == set(REPORT_FILES)
    assert "private-notes.csv" not in bundle["_snapshot"]


def test_checksum_consistent_but_invalid_rate_is_rejected(reports):
    path = reports / "weekly_engagement.csv"
    frame = pd.read_csv(path)
    frame.loc[0, "participation_rate"] = 999
    frame.to_csv(path, index=False)
    write_manifest(reports)
    with pytest.raises(ValueError, match="Inconsistent reporting rate"):
        load_bundle(reports)


def test_checksum_consistent_but_wrong_movements_are_rejected(reports):
    path = reports / "weekly_transitions.csv"
    frame = pd.read_csv(path)
    frame.loc[0, "paused"] += 1
    frame.to_csv(path, index=False)
    write_manifest(reports)
    with pytest.raises(ValueError, match="movements do not reconcile"):
        load_bundle(reports)


def test_unbounded_calendar_is_rejected_before_rendering(reports):
    path = reports / "metadata.json"
    metadata = json.loads(path.read_text())
    metadata["validation"]["complete_weeks"] = 1_000_000
    path.write_text(json.dumps(metadata))
    write_manifest(reports)
    with pytest.raises(ValueError, match="complete weeks must"):
        load_bundle(reports)


def test_manifest_cannot_select_arbitrary_paths(reports):
    path = reports / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest["files"]["../outside.csv"] = "untrusted"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="Unexpected report manifest"):
        read_snapshot(reports)


def test_missing_manifest_fails_with_rebuild_instruction(reports):
    (reports / "manifest.json").unlink()
    with pytest.raises(ValueError, match="Rebuild"):
        load_bundle(reports)


def test_bad_source_does_not_replace_last_verified_output(reports, selected, tmp_path):
    before = {name: (reports / name).read_bytes() for name in REPORT_FILES}
    selected["studentInfo.csv"].loc[1, "id_student"] = 1
    broken = tmp_path / "broken.zip"
    with zipfile.ZipFile(broken, "w") as source:
        for name, frame in selected.items():
            source.writestr(name, frame.to_csv(index=False))
    with pytest.raises(ContractError):
        run(broken, reports, "BBB", "2014J", "sql")
    assert before == {name: (reports / name).read_bytes() for name in REPORT_FILES}
    assert load_bundle(reports)["metadata"]["summary"]["total_clicks"] == 26


def test_duplicate_archive_member_is_rejected(tmp_path, selected):
    archive = tmp_path / "ambiguous.zip"
    with zipfile.ZipFile(archive, "w") as source:
        for name, frame in selected.items():
            source.writestr(name, frame.to_csv(index=False))
        source.writestr("nested/studentInfo.csv", selected["studentInfo.csv"].to_csv(index=False))
    with pytest.raises(ValueError, match="ambiguous duplicate"):
        select_offering(archive, "BBB", "2014J")


def test_oversized_archive_is_rejected_without_reading_it(archive, monkeypatch):
    monkeypatch.setattr("learnscope.data.MAX_ARCHIVE_BYTES", 1)
    with pytest.raises(ValueError, match="64 MiB limit"):
        select_offering(archive, "BBB", "2014J")


@pytest.mark.parametrize("bounds", [(3, 1), (-1, 2), (0, 1000), (0.5, 2)])
def test_invalid_week_ranges_are_rejected(reports, bounds):
    with pytest.raises(ValueError):
        selected_weeks(load_bundle(reports), *bounds)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "10", True])
def test_interval_rejects_nonfinite_or_non_numeric_inputs(bad):
    with pytest.raises(ValueError):
        wilson_interval(bad, 10)


def test_statistics_rejects_ambiguous_aggregates():
    duplicated = pd.DataFrame(
        {"engagement_band": ["A", "A"], "final_result": ["Pass", "Pass"], "learners": [2, 2]}
    )
    with pytest.raises(ValueError, match="unique band/outcome"):
        outcome_statistics(duplicated)
