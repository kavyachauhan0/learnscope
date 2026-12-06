import zipfile

import pandas as pd
import pytest


@pytest.fixture
def selected():
    """Tiny hand-calculable synthetic fixture, never used as dashboard demo data."""
    prefix = {"code_module": "BBB", "code_presentation": "2014J"}
    students = pd.DataFrame(
        [
            {**prefix, "id_student": student, "final_result": outcome}
            for student, outcome in [
                (1, "Pass"),
                (2, "Distinction"),
                (3, "Fail"),
                (4, "Withdrawn"),
                (5, "Pass"),
            ]
        ]
    )
    rows = [
        (1, 10, 1, 2),
        (1, 10, 8, 3),
        (1, 10, 22, 1),
        (2, 10, 0, 4),
        (2, 10, 9, 2),
        (2, 10, 14, 5),
        (3, 11, 7, 3),
        (3, 11, 15, 2),
        (5, 11, 21, 4),
        (1, 10, -1, 100),
        (1, 10, 28, 900),
        (4, 10, 14, 0),
    ]
    activity = pd.DataFrame(
        [
            {**prefix, "id_student": student, "id_site": site, "date": day, "sum_click": clicks}
            for student, site, day, clicks in rows
        ]
    )
    resources = pd.DataFrame(
        [
            {**prefix, "id_site": 10, "activity_type": "forumng"},
            {**prefix, "id_site": 11, "activity_type": "quiz"},
        ]
    )
    return {
        "studentInfo.csv": students,
        "studentVle.csv": activity,
        "vle.csv": resources,
        "courses.csv": pd.DataFrame([{**prefix, "module_presentation_length": 30}]),
    }


@pytest.fixture
def archive(tmp_path, selected):
    path = tmp_path / "fixture.zip"
    with zipfile.ZipFile(path, "w") as source:
        for name, frame in selected.items():
            source.writestr(name, frame.to_csv(index=False))
    return path
