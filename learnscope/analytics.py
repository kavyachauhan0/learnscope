"""Shared metric calculations for the dashboard, reports, and tests."""

from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path

import pandas as pd

from learnscope.guardrails import (
    REPORT_TABLES,
    read_snapshot,
    require_whole_number,
    validate_reports,
)

TABLES = list(REPORT_TABLES)
RESOURCE_LABELS = {
    "oucontent": "Course content",
    "homepage": "Course homepage",
    "forumng": "Discussion forum",
    "resource": "Resources",
    "subpage": "Course subpage",
    "glossary": "Glossary",
    "url": "External links",
    "oucollaborate": "Live collaboration",
    "quiz": "Quizzes",
    "questionnaire": "Questionnaires",
}


def load_bundle(folder: Path, *, check_manifest: bool = True) -> dict:
    payloads = (
        read_snapshot(folder)
        if check_manifest
        else {
            name: (folder / name).read_bytes()
            for name in [*(f"{table}.csv" for table in TABLES), "metadata.json"]
        }
    )
    result = {name: pd.read_csv(BytesIO(payloads[f"{name}.csv"])) for name in TABLES}
    result["metadata"] = json.loads(payloads["metadata.json"])
    validate_reports(result)
    result["_snapshot"] = payloads
    return result


def selected_weeks(bundle: dict, start: int, end: int) -> pd.DataFrame:
    last_week = bundle["metadata"]["validation"]["complete_weeks"] - 1
    start = require_whole_number(start, "start week", 0, last_week)
    end = require_whole_number(end, "end week", start, last_week)
    if not 0 <= start <= end <= last_week:
        raise ValueError("Select an ordered range of observed complete weeks.")
    weekly = bundle["weekly_engagement"]
    return weekly.loc[weekly.course_week.between(start, end)].copy()


def transition_return(weekly: pd.DataFrame) -> float | None:
    """Weighted return, restricted to transitions whose two weeks are in the selection."""
    eligible = weekly.loc[
        weekly.course_week.add(1).isin(weekly.course_week) & weekly.returned_next_week.notna()
    ]
    denominator = eligible.active_learners.sum()
    return float(eligible.returned_next_week.sum() / denominator) if denominator else None


def investigate_week(bundle: dict, week: int) -> dict:
    transitions = bundle["weekly_transitions"]
    matches = transitions.loc[transitions.course_week == week]
    if len(matches) != 1:
        raise ValueError("Select a week with an observed preceding teaching week.")
    movement = {key: int(value) for key, value in matches.iloc[0].to_dict().items()}
    resources = bundle["resource_usage"]
    previous = resources.loc[resources.course_week == week - 1].set_index("activity_type").clicks
    current = resources.loc[resources.course_week == week].set_index("activity_type").clicks
    changes = pd.concat(
        [previous.rename("previous_clicks"), current.rename("current_clicks")], axis=1
    )
    changes = changes.fillna(0).astype(int)
    changes["click_change"] = changes.current_clicks - changes.previous_clicks
    changes["resource_label"] = [RESOURCE_LABELS.get(key, key) for key in changes.index]
    changes = changes.sort_values("click_change").reset_index()
    if int(changes.click_change.sum()) != movement["current_clicks"] - movement["previous_clicks"]:
        raise ValueError("Resource changes do not reconcile with weekly click changes.")
    movement["net_active_change"] = movement["currently_active"] - movement["previously_active"]
    return {"movement": movement, "resource_changes": changes}


def observations(bundle: dict, start: int, end: int) -> list[str]:
    weekly = selected_weeks(bundle, start, end)
    if weekly.empty:
        return ["No complete weeks are selected."]
    findings = []
    if weekly.active_learners.max() > 0:
        peak = weekly.loc[weekly.active_learners.idxmax()]
        findings.append(
            f"Week {int(peak.course_week) + 1} has the most active learners in this selection: "
            f"{int(peak.active_learners):,}, or "
            f"{peak.participation_rate:.1%} of enrolled learners. "
            "Compare the course schedule before suggesting why participation peaked."
        )
    rate = transition_return(weekly)
    if rate is not None:
        findings.append(
            f"Across adjacent selected weeks, {rate:.1%} of active learner-week observations "
            "are followed by activity in the next week. This is weighted by each week's "
            "active learners; it is not a count of unique retained students."
        )
    resources = bundle["resource_usage"]
    resources = resources.loc[resources.course_week.between(start, end)]
    totals = resources.groupby("activity_type").clicks.sum().sort_values(ascending=False)
    if not totals.empty and totals.sum() > 0:
        findings.append(
            f"{RESOURCE_LABELS.get(totals.index[0], totals.index[0])} "
            f"({totals.index[0]}) accounts for "
            f"{totals.iloc[0] / totals.sum():.1%} of selected recorded clicks "
            f"({int(totals.iloc[0]):,}). Click volume does not establish resource effectiveness."
        )
    return findings or ["There is no positive recorded activity in the selected weeks."]
