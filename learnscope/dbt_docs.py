"""Generate actual dbt documentation and catalog from the local, built warehouse."""

from __future__ import annotations

import os
import subprocess
import sys

from learnscope.pipeline import DBT, ROOT


def main() -> None:
    database = ROOT / "output" / "learnscope.duckdb"
    if not database.exists():
        raise SystemExit("Build the warehouse first: python -m learnscope.pipeline")
    destination = ROOT / "output" / "dbt-docs"
    environment = os.environ.copy()
    environment.update({"LEARNSCOPE_DB": str(database), "DBT_SEND_ANONYMOUS_USAGE_STATS": "false"})
    runner = (
        "from dbt.cli.main import dbtRunner; import sys; "
        "r=dbtRunner().invoke(sys.argv[1:]); sys.exit(0 if r.success else 1)"
    )
    subprocess.run(
        [
            sys.executable,
            "-c",
            runner,
            "docs",
            "generate",
            "--static",
            "--project-dir",
            str(DBT),
            "--profiles-dir",
            str(DBT),
            "--target-path",
            str(destination),
            "--log-path",
            str(ROOT / "output/dbt-logs"),
        ],
        check=True,
        env=environment,
    )
    print(f"\nDocs generated in {destination}")
    print("Preview: python -m http.server 8766 --bind 127.0.0.1 --directory output/dbt-docs")
    print("Then open http://127.0.0.1:8766/ and use the lineage graph control.")


if __name__ == "__main__":
    main()
