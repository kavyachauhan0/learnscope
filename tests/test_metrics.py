import duckdb
import pandas as pd
import pytest

from learnscope.analytics import load_bundle, observations, transition_return
from learnscope.data import select_offering, validate
from learnscope.pipeline import build_models, prepare_database, run, verify_database


def warehouse(tmp_path, selected):
    report = validate(selected)
    database = tmp_path / "fixture.duckdb"
    prepare_database(database, selected, report)
    build_models(database, engine="sql")
    return database


def test_known_weekly_counts_and_weighted_return(tmp_path, selected):
    database = warehouse(tmp_path, selected)
    with duckdb.connect(str(database)) as connection:
        weekly = connection.execute("select * from weekly_engagement order by course_week").df()
        learners = connection.execute("select * from learner_summary").df()
    assert weekly.active_learners.tolist() == [2, 3, 2, 2]
    assert weekly.clicks.tolist() == [6, 8, 7, 5]
    assert weekly.returned_next_week.iloc[:3].tolist() == [2, 2, 0]
    assert pd.isna(weekly.returned_next_week.iloc[-1])
    assert transition_return(weekly) == pytest.approx(4 / 7)
    assert transition_return(weekly.iloc[1:3]) == pytest.approx(2 / 3)
    assert transition_return(weekly.iloc[:1]) is None
    assert learners.loc[learners.id_student == 4, "clicks"].item() == 0
    assert learners.clicks.sum() == 26  # Excludes pre-course, partial-week and zero clicks.
    assert verify_database(database)["status"] == "passed"


def test_cohorts_do_not_fill_unobserved_future_with_zero(tmp_path, selected):
    database = warehouse(tmp_path, selected)
    with duckdb.connect(str(database)) as connection:
        cohorts = connection.execute("select * from cohort_retention").df()
    first = cohorts.loc[cohorts.cohort_week == 0].sort_values("weeks_since_first_activity")
    assert first.retention_rate.tolist() == [1, 1, 0.5, 0.5]
    assert first.cohort_size.tolist() == [2, 2, 2, 2]
    last = cohorts.loc[cohorts.cohort_week == 3]
    assert len(last) == 1
    assert last.weeks_since_first_activity.item() == 0


def test_inactive_week_is_preserved(tmp_path, selected):
    activity = selected["studentVle.csv"]
    selected["studentVle.csv"] = activity.loc[~activity.date.between(14, 20)].copy()
    database = warehouse(tmp_path, selected)
    with duckdb.connect(str(database)) as connection:
        row = connection.execute("select * from weekly_engagement where course_week=2").df().iloc[0]
    assert row.active_learners == 0
    assert row.clicks == 0
    assert pd.isna(row.next_week_return_rate)


@pytest.mark.parametrize("fault", ["duplicate_resource", "missing_student", "negative_clicks"])
def test_rejects_inputs_that_would_corrupt_metrics(selected, fault):
    if fault == "duplicate_resource":
        selected["vle.csv"] = pd.concat([selected["vle.csv"], selected["vle.csv"].iloc[:1]])
    elif fault == "missing_student":
        selected["studentVle.csv"].loc[0, "id_student"] = 999
    else:
        selected["studentVle.csv"].loc[0, "sum_click"] = -1
    with pytest.raises(ValueError):
        validate(selected)


def test_bundle_reconciles_and_rebuild_is_repeatable(tmp_path, archive):
    output = tmp_path / "reports"
    run(archive, output, "BBB", "2014J", "sql")
    first = load_bundle(output)
    run(archive, output, "BBB", "2014J", "sql")
    second = load_bundle(output)
    pd.testing.assert_frame_equal(first["weekly_engagement"], second["weekly_engagement"])
    assert second["metadata"]["summary"] == {
        "enrolled_learners": 5,
        "participating_learners": 4,
        "total_clicks": 26,
    }
    assert len(observations(second, 0, 3)) == 3
    assert second["weekly_engagement"].clicks.sum() == 26


def test_wrong_offering_fails_clearly(archive):
    selected = select_offering(archive, "ZZZ", "2014J")
    with pytest.raises(ValueError, match="No selected records"):
        validate(selected)


def test_dbt_build_matches_same_sql_models(tmp_path, selected):
    report = validate(selected)
    database = tmp_path / "dbt_fixture.duckdb"
    prepare_database(database, selected, report)
    build_models(database, engine="dbt")
    assert verify_database(database)["status"] == "passed"
    with duckdb.connect(str(database)) as connection:
        assert connection.execute("select sum(clicks) from weekly_engagement").fetchone()[0] == 26
