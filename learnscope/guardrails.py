"""Bounded report snapshots and metric checks at the dashboard's trust boundary."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

REPORT_TABLES = (
    "weekly_engagement",
    "cohort_retention",
    "weekly_retention",
    "resource_usage",
    "outcome_comparison",
    "weekly_transitions",
)
REPORT_FILES = tuple(f"{table}.csv" for table in REPORT_TABLES) + (
    "metadata.json",
    "statistics.json",
    "FINDINGS.txt",
)
MAX_REPORT_BYTES = 2 * 1024 * 1024
MAX_COMPLETE_WEEKS = 104
MAX_LEARNERS = 10_000


def write_manifest(folder: Path) -> None:
    manifest = {"version": 1, "files": {}}
    for name in REPORT_FILES:
        payload = (folder / name).read_bytes()
        if len(payload) > MAX_REPORT_BYTES:
            raise ValueError(f"Report exceeds the {MAX_REPORT_BYTES} byte limit: {name}")
        manifest["files"][name] = hashlib.sha256(payload).hexdigest()
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def read_snapshot(folder: Path) -> dict[str, bytes]:
    manifest_path = folder / "manifest.json"
    if not manifest_path.exists() or manifest_path.stat().st_size > 16_384:
        raise ValueError("Reporting manifest is missing or invalid. Rebuild the reporting bundle.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        not isinstance(manifest, dict)
        or manifest.get("version") != 1
        or not isinstance(manifest.get("files"), dict)
        or set(manifest["files"]) != set(REPORT_FILES)
    ):
        raise ValueError("Unexpected report manifest. Rebuild the reporting bundle.")
    payloads = {}
    for name in REPORT_FILES:
        path = folder / name
        if path.stat().st_size > MAX_REPORT_BYTES:
            raise ValueError(f"Report is too large: {name}")
        # Read once: the bytes validated here are exactly the bytes parsed downstream.
        with path.open("rb") as handle:
            payload = handle.read(MAX_REPORT_BYTES + 1)
        if len(payload) > MAX_REPORT_BYTES:
            raise ValueError(f"Report is too large: {name}")
        if hashlib.sha256(payload).hexdigest() != manifest["files"][name]:
            raise ValueError(f"Report integrity check failed for {name}. Rebuild the bundle.")
        payloads[name] = payload
    return payloads


def require_whole_number(value, name: str, minimum: int, maximum: int) -> int:
    if (
        isinstance(value, (bool, str))
        or not isinstance(value, (int, float, np.number))
        or not math.isfinite(value)
        or value % 1
        or not minimum <= value <= maximum
    ):
        raise ValueError(f"{name} must be a whole number between {minimum} and {maximum}.")
    return int(value)


def _counts(frame: pd.DataFrame, columns: list[str], name: str, nullable=()) -> None:
    for column in columns:
        if column not in frame:
            raise ValueError(f"Missing reporting column: {name}.{column}")
        series = frame[column]
        if series.empty:
            continue
        if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
            raise ValueError(f"Nonnumeric reporting count: {name}.{column}")
        if column not in nullable and series.isna().any():
            raise ValueError(f"Missing reporting count: {name}.{column}")
        present = series.dropna()
        if not np.isfinite(present).all() or (present < 0).any() or not present.mod(1).eq(0).all():
            raise ValueError(f"Invalid reporting count: {name}.{column}")


def _unique(frame: pd.DataFrame, columns: list[str], name: str) -> None:
    if not set(columns) <= set(frame.columns) or frame[columns].isna().any().any():
        raise ValueError(f"Missing report key: {name}")
    if frame.duplicated(columns).any():
        raise ValueError(f"Duplicate report key: {name}")


def _rates(actual: pd.Series, numerator: pd.Series, denominator: pd.Series, name: str) -> None:
    if actual.empty and numerator.empty and denominator.empty:
        return
    if not pd.api.types.is_numeric_dtype(actual):
        raise ValueError(f"Invalid reporting rate: {name}")
    expected = numerator / denominator.replace(0, np.nan)
    if not np.allclose(actual.astype(float), expected.astype(float), equal_nan=True, atol=1e-9):
        raise ValueError(f"Inconsistent reporting rate: {name}")


def validate_reports(bundle: dict) -> None:
    """Check exported aggregates independently of a metadata 'passed' flag."""
    try:
        metadata = bundle["metadata"]
        weeks = require_whole_number(
            metadata["validation"]["complete_weeks"], "complete weeks", 2, MAX_COMPLETE_WEEKS
        )
        enrolled = require_whole_number(
            metadata["summary"]["enrolled_learners"], "enrolled learners", 1, MAX_LEARNERS
        )
        participants = require_whole_number(
            metadata["summary"]["participating_learners"], "participating learners", 0, enrolled
        )
        total_clicks = require_whole_number(
            metadata["summary"]["total_clicks"], "recorded clicks", 0, 10**12
        )
        weekly = bundle["weekly_engagement"].sort_values("course_week")
        _unique(weekly, ["course_week"], "weekly_engagement")
        _counts(
            weekly,
            ["course_week", "active_learners", "enrolled_learners", "clicks", "returned_next_week"],
            "weekly_engagement",
            ["returned_next_week"],
        )
        if weekly.course_week.tolist() != list(range(weeks)):
            raise ValueError("The report calendar is incomplete or out of bounds.")
        if (
            not weekly.enrolled_learners.eq(enrolled).all()
            or (weekly.active_learners > enrolled).any()
        ):
            raise ValueError("Participation counts exceed the enrolled baseline.")
        if (
            weekly.returned_next_week.iloc[:-1].isna().any()
            or pd.notna(weekly.returned_next_week.iloc[-1])
            or (weekly.returned_next_week > weekly.active_learners).any()
            or (
                weekly.returned_next_week.iloc[:-1].to_numpy()
                > weekly.active_learners.iloc[1:].to_numpy()
            ).any()
        ):
            raise ValueError("Next-week return counts are inconsistent with observation bounds.")
        _rates(
            weekly.participation_rate,
            weekly.active_learners,
            weekly.enrolled_learners,
            "participation",
        )
        _rates(
            weekly.next_week_return_rate,
            weekly.returned_next_week,
            weekly.active_learners,
            "next-week return",
        )
        expected_change = weekly.active_learners.diff()
        if not np.allclose(weekly.active_change, expected_change, equal_nan=True):
            raise ValueError("Weekly change does not match the activity counts.")
        if int(weekly.clicks.sum()) != total_clicks:
            raise ValueError("Report click totals disagree with metadata.")

        resources = bundle["resource_usage"]
        _unique(resources, ["course_week", "activity_type"], "resource_usage")
        _counts(resources, ["course_week", "clicks", "active_learners"], "resource_usage")
        if (
            not resources.course_week.between(0, weeks - 1).all()
            or (
                not resources.empty
                and not resources.activity_type.str.fullmatch(r"[a-z][a-z0-9_]{0,63}").all()
            )
            or (resources.active_learners > enrolled).any()
        ):
            raise ValueError("Resource report has invalid labels, counts or weeks.")
        per_week = resources.groupby("course_week").clicks.sum().reindex(range(weeks), fill_value=0)
        if per_week.tolist() != weekly.clicks.tolist():
            raise ValueError("Resource report does not reconcile with weekly clicks.")

        cohorts = bundle["cohort_retention"]
        _unique(cohorts, ["cohort_week", "weeks_since_first_activity"], "cohort_retention")
        _counts(
            cohorts,
            ["cohort_week", "weeks_since_first_activity", "cohort_size", "retained_learners"],
            "cohort_retention",
        )
        for first, rows in cohorts.groupby("cohort_week"):
            first = int(first)
            rows = rows.sort_values("weeks_since_first_activity")
            if (
                first >= weeks
                or rows.weeks_since_first_activity.tolist() != list(range(weeks - first))
                or rows.cohort_size.nunique() != 1
                or rows.cohort_size.iloc[0] < 1
                or rows.retained_learners.iloc[0] != rows.cohort_size.iloc[0]
                or (rows.retained_learners > rows.cohort_size).any()
            ):
                raise ValueError("Cohort observation bounds or counts are inconsistent.")
        _rates(
            cohorts.retention_rate,
            cohorts.retained_learners,
            cohorts.cohort_size,
            "cohort retention",
        )
        if int(cohorts.groupby("cohort_week").cohort_size.first().sum()) != participants:
            raise ValueError("Cohort sizes disagree with participating learners.")
        cohort_activity = (
            cohorts.assign(course_week=cohorts.cohort_week + cohorts.weeks_since_first_activity)
            .groupby("course_week")
            .retained_learners.sum()
            .reindex(range(weeks), fill_value=0)
        )
        if cohort_activity.tolist() != weekly.active_learners.tolist():
            raise ValueError("Cohort activity does not reconcile with weekly active learners.")

        retention = bundle["weekly_retention"].sort_values("weeks_since_first_activity")
        _unique(retention, ["weeks_since_first_activity"], "weekly_retention")
        _counts(
            retention,
            [
                "weeks_since_first_activity",
                "active_learners",
                "eligible_learners",
                "eligible_cohorts",
            ],
            "weekly_retention",
        )
        expected_retention = (
            cohorts.groupby("weeks_since_first_activity")
            .agg(
                active_learners=("retained_learners", "sum"),
                eligible_learners=("cohort_size", "sum"),
                eligible_cohorts=("cohort_week", "size"),
            )
            .sort_index()
        )
        if retention.weeks_since_first_activity.tolist() != expected_retention.index.tolist():
            raise ValueError("Retention offsets disagree with observed follow-up.")
        for column in ["active_learners", "eligible_learners", "eligible_cohorts"]:
            if retention[column].tolist() != expected_retention[column].tolist():
                raise ValueError("Weekly retention does not reconcile with cohort counts.")
        _rates(
            retention.retention_rate,
            retention.active_learners,
            retention.eligible_learners,
            "weekly retention",
        )

        outcomes = bundle["outcome_comparison"]
        _unique(outcomes, ["engagement_band", "final_result"], "outcome_comparison")
        _counts(outcomes, ["learners"], "outcome_comparison")
        if (
            not outcomes.final_result.isin(["Pass", "Distinction", "Fail", "Withdrawn"]).all()
            or not outcomes.engagement_band.isin(
                [
                    "No recorded activity",
                    "01-04 active weeks",
                    "05-12 active weeks",
                    "13+ active weeks",
                ]
            ).all()
            or int(outcomes.learners.sum()) != enrolled
        ):
            raise ValueError("Outcome categories or learner totals are inconsistent.")

        transitions = bundle["weekly_transitions"].sort_values("course_week")
        _unique(transitions, ["course_week"], "weekly_transitions")
        _counts(
            transitions,
            [
                "course_week",
                "enrolled_learners",
                "previously_active",
                "currently_active",
                "stayed_active",
                "paused",
                "first_active",
                "resumed",
                "inactive_both",
                "previous_clicks",
                "current_clicks",
            ],
            "weekly_transitions",
        )
        if transitions.course_week.tolist() != list(range(1, weeks)):
            raise ValueError("Transition calendar does not match the report period.")
        t = transitions
        if (
            not t.enrolled_learners.eq(enrolled).all()
            or not (t.stayed_active + t.paused).eq(t.previously_active).all()
            or not (t.stayed_active + t.first_active + t.resumed).eq(t.currently_active).all()
            or not (t.stayed_active + t.paused + t.first_active + t.resumed + t.inactive_both)
            .eq(enrolled)
            .all()
            or t.currently_active.tolist() != weekly.active_learners.iloc[1:].tolist()
            or t.previously_active.tolist() != weekly.active_learners.iloc[:-1].tolist()
            or t.previous_clicks.tolist() != weekly.clicks.iloc[:-1].tolist()
            or t.current_clicks.tolist() != weekly.clicks.iloc[1:].tolist()
        ):
            raise ValueError("Learner movements do not reconcile with the weekly report.")
    except (KeyError, AttributeError, TypeError) as error:
        raise ValueError(f"Reporting bundle is missing required fields: {error}") from error
