"""Download the official archive and select one offering without loading 433 MB into RAM."""

from __future__ import annotations

import hashlib
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from learnscope.contracts import enforce_contracts
from learnscope.guardrails import MAX_COMPLETE_WEEKS, MAX_LEARNERS

MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_MEMBER_BYTES = 512 * 1024 * 1024
MAX_SELECTED_ACTIVITY_ROWS = 2_000_000

SOURCE_URL = (
    "https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip"
)
SOURCE_PAGE = "https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset"
COLUMNS = {
    "studentInfo.csv": ["code_module", "code_presentation", "id_student", "final_result"],
    "studentVle.csv": [
        "code_module",
        "code_presentation",
        "id_student",
        "id_site",
        "date",
        "sum_click",
    ],
    "vle.csv": ["code_module", "code_presentation", "id_site", "activity_type"],
    "courses.csv": ["code_module", "code_presentation", "module_presentation_length"],
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(destination: Path) -> Path:
    """Atomic, streaming HTTPS download. No credentials or archive extraction needed."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if destination.stat().st_size > MAX_ARCHIVE_BYTES:
            raise ValueError("Source archive exceeds the 64 MiB limit.")
        if zipfile.is_zipfile(destination):
            return destination
    temporary = destination.with_suffix(".download")
    request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "LearnScope/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response, temporary.open("wb") as out:
            total = 0
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_ARCHIVE_BYTES:
                    raise ValueError("Source archive exceeds the 64 MiB limit.")
                out.write(chunk)
        if not zipfile.is_zipfile(temporary):
            raise ValueError("The downloaded file is not a ZIP archive.")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def select_offering(archive: Path, module: str, presentation: str) -> dict[str, pd.DataFrame]:
    if archive.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("Source archive exceeds the 64 MiB limit.")
    selected = {}
    with zipfile.ZipFile(archive) as source:
        # Reading named members avoids path traversal and large extracted files.
        members = {Path(name).name: name for name in source.namelist()}
        for filename, columns in COLUMNS.items():
            if filename not in members:
                raise ValueError(f"Archive is missing {filename}.")
            matching = [name for name in source.namelist() if Path(name).name == filename]
            if len(matching) != 1:
                raise ValueError(f"Archive has ambiguous duplicate members: {filename}.")
            if source.getinfo(members[filename]).file_size > MAX_MEMBER_BYTES:
                raise ValueError(f"Uncompressed source member exceeds 512 MiB: {filename}.")
            chunks = []
            selected_rows = 0
            with source.open(members[filename]) as handle:
                for chunk in pd.read_csv(handle, usecols=columns, chunksize=100_000):
                    mask = (chunk.code_module == module) & (chunk.code_presentation == presentation)
                    if mask.any():
                        selected_rows += int(mask.sum())
                        limit = (
                            MAX_SELECTED_ACTIVITY_ROWS if filename == "studentVle.csv" else 10_000
                        )
                        if selected_rows > limit:
                            raise ValueError(
                                f"Selected offering exceeds the {limit:,}-row limit in {filename}."
                            )
                        chunks.append(chunk.loc[mask].copy())
            selected[filename] = (
                pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame(columns=columns)
            )
    return selected


def validate(selected: dict[str, pd.DataFrame]) -> dict:
    """Fail on ambiguous joins or invalid values rather than silently altering records."""
    for name, columns in COLUMNS.items():
        frame = selected[name]
        if frame.empty:
            raise ValueError(f"No selected records in {name}; check the course offering.")
        if frame[columns].isna().any().any():
            raise ValueError(f"Missing required values in {name}.")

    students = selected["studentInfo.csv"]
    resources = selected["vle.csv"]
    activity = selected["studentVle.csv"]
    courses = selected["courses.csv"]
    if len(courses) != 1:
        raise ValueError("Select exactly one course offering.")
    for frame, columns in [
        (students, ["id_student"]),
        (resources, ["id_site"]),
        (activity, ["id_student", "id_site", "date", "sum_click"]),
        (courses, ["module_presentation_length"]),
    ]:
        for column in columns:
            numbers = pd.to_numeric(frame[column], errors="raise")
            if not numbers.mod(1).eq(0).all():
                raise ValueError(f"{column} must contain whole numbers.")
            frame[column] = numbers.astype("int64")
    contracts = enforce_contracts(selected)
    if (activity.sum_click < 0).any():
        raise ValueError("Click counts cannot be negative.")
    if not activity.id_student.isin(students.id_student).all():
        raise ValueError("Activity references an unknown student.")
    if not activity.id_site.isin(resources.id_site).all():
        raise ValueError("Activity references an unknown resource.")
    if not students.final_result.isin(["Pass", "Distinction", "Fail", "Withdrawn"]).all():
        raise ValueError("Unexpected final course outcome.")
    days = int(courses.module_presentation_length.iloc[0])
    if days < 14:
        raise ValueError("At least two complete weeks are needed for return-rate analysis.")
    if days // 7 > MAX_COMPLETE_WEEKS or len(students) > MAX_LEARNERS:
        raise ValueError("The selected offering exceeds the dashboard's supported size.")
    return {
        "status": "passed",
        "contracts": contracts,
        "checks": [
            "required fields",
            "integer fields",
            "unique dimension keys",
            "student references",
            "resource references",
            "nonnegative clicks",
            "allowed outcomes",
            "course length",
        ],
        "selected_source_rows": {name: len(frame) for name, frame in selected.items()},
        "repeated_activity_rows_preserved": int(activity.duplicated().sum()),
        "pre_course_rows_excluded": int((activity.date < 0).sum()),
        "partial_or_post_course_rows_excluded": int((activity.date >= (days // 7) * 7).sum()),
        "zero_click_rows_excluded": int((activity.sum_click == 0).sum()),
        "complete_weeks": days // 7,
        "course_length_days": days,
    }
