"""Executable data contracts, shared by the real loader and a labelled fault demonstration."""

from __future__ import annotations

import pandas as pd
import pandera.pandas as pa


class ContractError(ValueError):
    def __init__(self, failures: pd.DataFrame):
        self.failures = failures
        super().__init__(f"Data contracts rejected {len(failures)} reported failures.")


def schemas() -> dict[str, pa.DataFrameSchema]:
    common = {"code_module": pa.Column(str), "code_presentation": pa.Column(str)}
    return {
        "studentInfo.csv": pa.DataFrameSchema(
            {
                **common,
                "id_student": pa.Column(int, pa.Check.ge(0), unique=True),
                "final_result": pa.Column(
                    str, pa.Check.isin(["Pass", "Distinction", "Fail", "Withdrawn"])
                ),
            }
        ),
        "studentVle.csv": pa.DataFrameSchema(
            {
                **common,
                "id_student": pa.Column(int, pa.Check.ge(0)),
                "id_site": pa.Column(int, pa.Check.ge(0)),
                "date": pa.Column(int),
                "sum_click": pa.Column(int, pa.Check.ge(0)),
            }
        ),
        "vle.csv": pa.DataFrameSchema(
            {
                **common,
                "id_site": pa.Column(int, pa.Check.ge(0), unique=True),
                "activity_type": pa.Column(str),
            }
        ),
        "courses.csv": pa.DataFrameSchema(
            {
                **common,
                "module_presentation_length": pa.Column(int, pa.Check.ge(14)),
            }
        ),
    }


def audit_contract(table: str, frame: pd.DataFrame) -> pd.DataFrame:
    """Return all schema failures; never repair, drop, or coerce source data silently."""
    try:
        schemas()[table].validate(frame, lazy=True)
    except pa.errors.SchemaErrors as error:
        failures = error.failure_cases.copy()
        failures.insert(0, "table", table)
        return failures.astype(str)
    return pd.DataFrame(
        columns=["table", "schema_context", "column", "check", "failure_case", "index"]
    )


def enforce_contracts(selected: dict[str, pd.DataFrame]) -> dict:
    failures = [audit_contract(name, selected[name]) for name in schemas()]
    failures = pd.concat(failures, ignore_index=True)
    if not failures.empty:
        raise ContractError(failures)
    return {
        "status": "passed",
        "library": "Pandera",
        "version": "1.0",
        "tables": {
            name: {"rows": len(selected[name]), "columns": len(schema.columns)}
            for name, schema in schemas().items()
        },
    }


def contract_demo(broken: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Small synthetic records used only to demonstrate validation, not analytics."""
    frame = pd.DataFrame(
        {
            "code_module": ["DEMO"] * 3,
            "code_presentation": ["SYNTHETIC"] * 3,
            "id_student": [1, 2, 3],
            "final_result": ["Pass", "Fail", "Withdrawn"],
        }
    )
    if broken:
        frame.loc[1, "id_student"] = 1
        frame.loc[2, "final_result"] = "Unknown outcome"
    return frame, audit_contract("studentInfo.csv", frame)
