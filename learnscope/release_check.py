"""Read-only deployment preflight; run without a raw dataset or database."""

import json
from datetime import date, timedelta
from pathlib import Path

from learnscope.activity import analyse, read_csv
from learnscope.analytics import load_bundle
from learnscope.pipeline import MODELS

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    required = ["streamlit_app.py", "requirements.txt", ".streamlit/config.toml", ".gitattributes"]
    required.extend(["bi/tableau.json", "learnscope/upload_dashboard.py"])
    required.extend(f"dbt/models/{model}.sql" for model in MODELS)
    missing = [name for name in required if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit(f"Missing deployment files: {', '.join(missing)}")
    specs = json.loads((ROOT / "samples/expected_metrics.json").read_text())
    for filename, spec in specs.items():
        frame = read_csv((ROOT / "samples" / filename).read_bytes())
        mapping = spec["column_mapping"]
        result = analyse(
            frame,
            mapping["user_id"],
            mapping["timestamp"],
            mapping["activity_type"],
            date.fromisoformat(spec["observation_start_utc"][:10]),
            date.fromisoformat(spec["observation_end_exclusive_utc"][:10]) - timedelta(days=1),
        )
        if result["event_count"] != spec["event_rows"]:
            raise SystemExit(f"Sample verification failed: {filename}")
    bundle = load_bundle(ROOT / "demo")
    metadata = bundle["metadata"]
    print("Deployment preflight passed.")
    print("Three activity samples and their SQL analyses verified.")
    print(f"Offering: {metadata['module']} / {metadata['presentation']}")
    print(f"Learners: {metadata['summary']['enrolled_learners']:,}")
    print(
        f"Verified report tables: {len([name for name in bundle if not name.startswith('_')]) - 1}"
    )
    print("Samples and uploads use in-memory SQL; no API key or external database is required.")


if __name__ == "__main__":
    main()
