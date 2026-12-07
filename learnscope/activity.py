"""A small event-log pipeline: explicit mapping, bounded validation, readable DuckDB SQL."""

import io
import json
import zipfile
from datetime import timedelta
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 100_000


def read_csv(payload: bytes) -> pd.DataFrame:
    if not payload or len(payload) > MAX_BYTES or b"\x00" in payload:
        raise ValueError("Upload a nonempty UTF-8 CSV of at most 10 MiB.")
    try:
        frame = pd.read_csv(
            io.BytesIO(payload), dtype=str, encoding="utf-8-sig", nrows=MAX_ROWS + 1
        )
    except (ValueError, UnicodeError) as error:
        raise ValueError("The file could not be read as a UTF-8 CSV.") from error
    if frame.empty or len(frame) > MAX_ROWS or len(frame.columns) > 50:
        raise ValueError("Use 1–100,000 rows and no more than 50 columns.")
    return frame


def analyse(frame, user_column, time_column, type_column, start, end):
    columns = [user_column, time_column] + ([type_column] if type_column else [])
    if len(set(columns)) != len(columns) or not set(columns) <= set(frame.columns):
        raise ValueError("Choose distinct existing columns for ID, timestamp and activity type.")
    days = (end - start).days + 1
    if days < 14 or days > 728:
        raise ValueError("Choose an observation period of 14–728 days (at least two full weeks).")
    weeks = days // 7
    ids = frame[user_column].astype("string").str.strip()
    if ids.isna().any() or ids.eq("").any() or ids.str.len().gt(128).any():
        raise ValueError("User IDs must be present and contain 1–128 characters.")
    raw_times = frame[time_column].astype("string").str.strip()
    if not raw_times.str.match(r"^\d{4}-\d{2}-\d{2}(?:$|[T ])", na=False).all():
        raise ValueError("Use ISO dates such as 2026-01-05 or 2026-01-05T09:00:00Z.")
    times = pd.to_datetime(raw_times, utc=True, format="mixed", errors="coerce")
    if times.isna().any():
        raise ValueError("Some timestamps are invalid. Correct them before analysing.")
    types = (
        frame[type_column].astype("string").str.strip()
        if type_column
        else pd.Series("activity", index=frame.index, dtype="string")
    )
    if types.isna().any() or types.eq("").any() or types.str.len().gt(80).any():
        raise ValueError("Activity types must be present and no longer than 80 characters.")
    if ids.nunique() > 10_000 or types.nunique() > 50:
        raise ValueError("Use at most 10,000 observed users and 50 activity types.")
    events = pd.DataFrame({"user_id": ids, "event_time": times, "activity_type": types})
    origin = pd.Timestamp(start, tz="UTC")
    cutoff = origin + pd.Timedelta(weeks=weeks)
    included = events.event_time.ge(origin) & events.event_time.lt(cutoff)
    omitted = int((~included).sum())
    events = events.loc[included].copy()
    if events.empty:
        raise ValueError("No events fall in the selected complete observation weeks.")
    duplicates = int(events.duplicated().sum())
    if duplicates:
        raise ValueError(
            f"Found {duplicates} exact repeated ID/time/type rows. Review and resolve them first; "
            "the app cannot tell legitimate repeated events from accidental duplicates."
        )
    events["week_index"] = ((events.event_time - origin).dt.days // 7).astype(int)
    calendar = pd.DataFrame({"week_index": range(weeks)})
    with duckdb.connect(":memory:") as db:
        db.execute("set memory_limit='512MB'")
        db.execute("set threads=2")
        db.register("events", events)
        db.register("calendar", calendar)
        reports = {
            name: db.execute((ROOT / "sql" / f"{name}.sql").read_text()).df()
            for name in [
                "weekly_activity",
                "weekly_retention",
                "resource_activity",
                "weekly_movements",
            ]
        }
    if int(reports["weekly_activity"].event_count.sum()) != len(events):
        raise ValueError("Event totals failed to reconcile.")
    movements = reports["weekly_movements"]
    if (
        not (movements.first_active + movements.resumed - movements.paused)
        .eq(movements.currently_active - movements.previously_active)
        .all()
    ):
        raise ValueError("Learner movements failed to reconcile.")
    return {
        "reports": reports,
        "observed_users": int(events.user_id.nunique()),
        "event_count": len(events),
        "omitted_rows": omitted,
        "complete_weeks": weeks,
        "start": start.isoformat(),
        "end_exclusive": (start + timedelta(weeks=weeks)).isoformat(),
        "partial_days_excluded": days % 7,
    }


def export_pack(result, label):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, table in result["reports"].items():
            exported = table.copy()
            # Spreadsheet formula protection for user-controlled activity labels.
            for column in exported.select_dtypes(include=["object", "string"]).columns:
                exported[column] = exported[column].map(
                    lambda value: (
                        "'" + value
                        if isinstance(value, str)
                        and value.lstrip().startswith(("=", "+", "-", "@"))
                        else value
                    )
                )
            archive.writestr(f"{name}.csv", exported.to_csv(index=False))
        metadata = {key: value for key, value in result.items() if key != "reports"}
        archive.writestr("analysis.json", json.dumps({"dataset": label, **metadata}, indent=2))
    return buffer.getvalue()
