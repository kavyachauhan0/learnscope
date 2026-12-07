"""A single CLI builds the warehouse, verifies metrics, and exports the dashboard data."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from zipfile import BadZipFile

import duckdb
import pandas as pd
from jinja2 import Environment, StrictUndefined

from learnscope.contracts import ContractError
from learnscope.data import SOURCE_PAGE, SOURCE_URL, download, select_offering, sha256, validate
from learnscope.guardrails import write_manifest
from learnscope.statistics import outcome_statistics

ROOT = Path(__file__).resolve().parents[1]
DBT = ROOT / "dbt"
MODELS = [
    "stg_activity",
    "weekly_engagement",
    "cohort_retention",
    "weekly_retention",
    "learner_summary",
    "resource_usage",
    "weekly_transitions",
]
EXPORTS = [
    "weekly_engagement",
    "cohort_retention",
    "weekly_retention",
    "resource_usage",
    "weekly_transitions",
    "outcome_comparison",
]


def prepare_database(path: Path, selected: dict[str, pd.DataFrame], report: dict) -> None:
    with duckdb.connect(str(path)) as connection:
        connection.execute("SET memory_limit='1GB'")
        connection.execute("SET threads=2")
        connection.execute("CREATE SCHEMA raw")
        for name, filename in [
            ("students", "studentInfo.csv"),
            ("activity", "studentVle.csv"),
            ("resources", "vle.csv"),
        ]:
            connection.register("incoming", selected[filename])
            connection.execute(f"CREATE TABLE raw.{name} AS SELECT * FROM incoming")
            connection.unregister("incoming")
        weeks = pd.DataFrame({"course_week": range(report["complete_weeks"])})
        settings = pd.DataFrame({"complete_weeks": [report["complete_weeks"]]})
        connection.register("calendar", weeks)
        connection.register("configuration", settings)
        connection.execute("CREATE TABLE raw.weeks AS SELECT * FROM calendar")
        connection.execute("CREATE TABLE raw.settings AS SELECT * FROM configuration")


def render_sql(path: Path) -> str:
    """Execute the very same model SQL in fast, deterministic fixture tests."""
    environment = Environment(undefined=StrictUndefined)
    return environment.from_string(path.read_text(encoding="utf-8")).render(
        source=lambda schema, table: f"{schema}.{table}",
        ref=lambda name: name,
    )


def build_models(database: Path, engine: str = "dbt") -> None:
    if engine == "sql":
        with duckdb.connect(str(database)) as connection:
            for model in MODELS:
                query = render_sql(DBT / "models" / f"{model}.sql")
                connection.execute(f"CREATE OR REPLACE TABLE {model} AS {query}")
        return
    environment = os.environ.copy()
    environment.update(
        {
            "LEARNSCOPE_DB": str(database.resolve()),
            "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
            "DO_NOT_TRACK": "1",
        }
    )
    runner = (
        "from dbt.cli.main import dbtRunner; import sys; "
        "result=dbtRunner().invoke(sys.argv[1:]); sys.exit(0 if result.success else 1)"
    )
    subprocess.run(
        [
            sys.executable,
            "-c",
            runner,
            "build",
            "--project-dir",
            str(DBT),
            "--profiles-dir",
            str(DBT),
            "--target-path",
            str(database.parent / "dbt-target"),
            "--log-path",
            str(database.parent / "dbt-logs"),
        ],
        check=True,
        env=environment,
    )


def verify_database(database: Path) -> dict:
    with duckdb.connect(str(database), read_only=True) as connection:
        for test in sorted((DBT / "tests").glob("*.sql")):
            if connection.execute(render_sql(test)).fetchall():
                raise ValueError(f"Metric verification failed: {test.stem}")
        actual = connection.execute("SELECT count(*) FROM weekly_engagement").fetchone()[0]
        expected = connection.execute("SELECT complete_weeks FROM raw.settings").fetchone()[0]
        if actual != expected:
            raise ValueError("The weekly calendar has missing or extra weeks.")
        students = connection.execute("SELECT count(*) FROM raw.students").fetchone()[0]
        learner_rows = connection.execute("SELECT count(*) FROM learner_summary").fetchone()[0]
        if students != learner_rows:
            raise ValueError("Learners were lost or multiplied during transformation.")
        bad_baselines = connection.execute(
            "SELECT count(*) FROM cohort_retention "
            "WHERE weeks_since_first_activity = 0 AND retention_rate <> 1"
        ).fetchone()[0]
        if bad_baselines:
            raise ValueError("First-active-week cohort baselines must equal 100%.")
        return {
            "status": "passed",
            "checks": [
                "click totals reconcile across four models",
                "valid rate bounds",
                "complete weekly calendar",
                "all enrolled learners preserved",
                "cohort baseline equals 100%",
                "weekly movements reconcile with participation and clicks",
                "weekly retention reconciles with observed cohort follow-up",
            ],
        }


def export_reports(database: Path, destination: Path, metadata: dict) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(database), read_only=True) as connection:
        for table in EXPORTS[:-1]:
            connection.execute(f"SELECT * FROM {table}").df().to_csv(
                destination / f"{table}.csv", index=False
            )
        outcomes = connection.execute("""
            SELECT engagement_band, final_result, count(*)::integer AS learners,
                   avg(active_weeks) AS mean_active_weeks
            FROM learner_summary GROUP BY engagement_band, final_result
            ORDER BY engagement_band, final_result
        """).df()
        outcomes.to_csv(destination / "outcome_comparison.csv", index=False)
        (destination / "statistics.json").write_text(
            json.dumps(outcome_statistics(outcomes), indent=2), encoding="utf-8"
        )
        metadata["summary"] = (
            connection.execute("""
            SELECT count(*)::integer AS enrolled_learners,
                   count(*) FILTER (WHERE clicks > 0)::integer AS participating_learners,
                   coalesce(sum(clicks), 0)::bigint AS total_clicks
            FROM learner_summary
        """)
            .df()
            .iloc[0]
            .astype(int)
            .to_dict()
        )
    (destination / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    from learnscope.analytics import load_bundle, observations

    bundle = load_bundle(destination, check_manifest=False)
    findings = observations(bundle, 0, metadata["validation"]["complete_weeks"] - 1)
    (destination / "FINDINGS.txt").write_text(
        "# LearnScope findings\n\n"
        f"Source: OULAD, {metadata['module']} {metadata['presentation']}.\n\n"
        + "\n\n".join(f"{index + 1}. {finding}" for index, finding in enumerate(findings))
        + "\n\nThese are descriptive findings about recorded activity, not causal effects. "
        "Clicks are not study time. Outcomes are end-of-course labels.\n",
        encoding="utf-8",
    )
    write_manifest(destination)


def run(archive: Path, output: Path, module: str, presentation: str, engine: str) -> dict:
    start = time.perf_counter()
    selected = select_offering(archive, module, presentation)
    report = validate(selected)
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    # Build separately, so validation failures cannot replace a previously working dataset.
    with tempfile.TemporaryDirectory(prefix=".learnscope-build-", dir=output.parent) as folder:
        stage = Path(folder)
        database = stage / "learnscope.duckdb"
        prepare_database(database, selected, report)
        build_models(database, engine)
        verification = verify_database(database)
        metadata = {
            "dataset": "Open University Learning Analytics Dataset (OULAD)",
            "data_kind": "real anonymised historical data",
            "module": module,
            "presentation": presentation,
            "source": SOURCE_PAGE,
            "archive_url": SOURCE_URL,
            "archive_sha256": sha256(archive),
            "license": "CC BY 4.0",
            "attribution": "Jakub Kuzilek, Martin Hlosta, Zdenek Zdrahal; The Open University",
            "paper": "https://doi.org/10.1038/sdata.2017.171",
            "built_at_utc": datetime.now(timezone.utc).isoformat(),
            "engine": engine,
            "validation": report,
            "verification": verification,
            "duration_seconds": round(time.perf_counter() - start, 2),
        }
        export_reports(database, stage, metadata)
        output.mkdir(parents=True, exist_ok=True)
        for filename in (
            ["learnscope.duckdb", "metadata.json", "statistics.json", "FINDINGS.txt"]
            + [f"{name}.csv" for name in EXPORTS]
            + ["manifest.json"]
        ):
            os.replace(stage / filename, output / filename)
        # Keep dbt artifacts for inspecting test results and generating documentation.
        if (stage / "dbt-target").exists():
            shutil.copytree(stage / "dbt-target", output / "dbt-target", dirs_exist_ok=True)
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", default="BBB")
    parser.add_argument("--presentation", default="2014J")
    parser.add_argument("--archive", type=Path, default=ROOT / ".cache" / "oulad.zip")
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    parser.add_argument("--engine", choices=["dbt", "sql"], default="dbt")
    parser.add_argument("--bundle-demo", action="store_true")
    arguments = parser.parse_args()
    try:
        archive = download(arguments.archive)
        result = run(
            archive, arguments.output, arguments.module, arguments.presentation, arguments.engine
        )
        if arguments.bundle_demo:
            demo = ROOT / "demo"
            demo.mkdir(exist_ok=True)
            for filename in (
                ["metadata.json", "statistics.json", "FINDINGS.txt"]
                + [f"{name}.csv" for name in EXPORTS]
                + ["manifest.json"]
            ):
                shutil.copy2(arguments.output / filename, demo / filename)
        print(json.dumps(result, indent=2))
        print(f"\nReports ready: {arguments.output.resolve()}")
    except ContractError as error:
        report = ROOT / ".cache" / "contract_failures.csv"
        report.parent.mkdir(exist_ok=True)
        error.failures.to_csv(report, index=False)
        parser.exit(1, f"Build stopped: {error}\nDetailed failure report: {report}\n")
    except (ValueError, OSError, subprocess.CalledProcessError, BadZipFile) as error:
        parser.exit(1, f"Build failed: {error}\nSee MANUAL_STEPS.md for offline dataset setup.\n")


if __name__ == "__main__":
    main()
