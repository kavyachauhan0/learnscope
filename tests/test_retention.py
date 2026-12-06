import pandas as pd
import pytest

from learnscope.analytics import load_bundle
from learnscope.guardrails import write_manifest
from learnscope.pipeline import run


def test_retention_weights_only_observable_cohorts(tmp_path, archive):
    output = tmp_path / "reports"
    run(archive, output, "BBB", "2014J", "sql")
    retention = load_bundle(output)["weekly_retention"]
    # A,B first active at 0; C first active at 1; D first active at 3.
    # Late cohorts disappear from the denominator only when follow-up is unobserved.
    assert retention.weeks_since_first_activity.tolist() == [0, 1, 2, 3]
    assert retention.eligible_learners.tolist() == [4, 3, 3, 2]
    assert retention.active_learners.tolist() == [4, 3, 1, 1]
    assert retention.eligible_cohorts.tolist() == [3, 2, 2, 1]
    assert retention.retention_rate.tolist() == pytest.approx([1, 1, 1 / 3, 1 / 2])


def test_invalid_retention_is_blocked_even_with_updated_checksums(tmp_path, archive):
    output = tmp_path / "reports"
    run(archive, output, "BBB", "2014J", "sql")
    path = output / "weekly_retention.csv"
    frame = pd.read_csv(path)
    frame.loc[1, "eligible_learners"] += 1
    frame.to_csv(path, index=False)
    write_manifest(output)
    with pytest.raises(ValueError, match="retention does not reconcile"):
        load_bundle(output)
