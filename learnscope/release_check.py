"""Read-only deployment preflight; run without a raw dataset or database."""

from pathlib import Path

from learnscope.analytics import load_bundle
from learnscope.pipeline import MODELS

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    required = ["streamlit_app.py", "requirements.txt", ".streamlit/config.toml", ".gitattributes"]
    required.extend(f"dbt/models/{model}.sql" for model in MODELS)
    missing = [name for name in required if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit(f"Missing deployment files: {', '.join(missing)}")
    bundle = load_bundle(ROOT / "demo")
    metadata = bundle["metadata"]
    print("Deployment preflight passed.")
    print(f"Offering: {metadata['module']} / {metadata['presentation']}")
    print(f"Learners: {metadata['summary']['enrolled_learners']:,}")
    print(
        f"Verified report tables: {len([name for name in bundle if not name.startswith('_')]) - 1}"
    )
    print("Runtime uses only bundled aggregates; no raw download, API key or database is required.")


if __name__ == "__main__":
    main()
