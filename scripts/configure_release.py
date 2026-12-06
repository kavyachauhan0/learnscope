"""Set the README's real repository badge and, after publishing, its live demo link."""

import argparse
import re
from pathlib import Path
from urllib.parse import urlparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="GitHub OWNER/REPO")
    parser.add_argument("--app-url", help="Published https://name.streamlit.app URL")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", args.repository):
        parser.error("Repository must be GitHub OWNER/REPO.")
    if args.app_url:
        parsed = urlparse(args.app_url)
        if (
            parsed.scheme != "https"
            or parsed.username
            or parsed.password
            or parsed.port
            or not re.fullmatch(r"[a-z0-9-]+\.streamlit\.app", parsed.hostname or "")
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            parser.error("Use the published HTTPS Streamlit app URL, without extra parameters.")
    readme = Path(__file__).resolve().parents[1] / "README.md"
    content = readme.read_text(encoding="utf-8")
    start, end = "<!-- release-links:start -->", "<!-- release-links:end -->"
    if content.count(start) != 1 or content.count(end) != 1:
        parser.error("README release-link markers are missing or ambiguous.")
    workflow = f"https://github.com/{args.repository}/actions/workflows/ci.yml"
    demo = (
        f"**Live dashboard:** [{args.app_url}]({args.app_url})"
        if args.app_url
        else "**Live dashboard:** pending account publishing; see MANUAL_STEPS.md."
    )
    block = f"{start}\n[![LearnScope CI]({workflow}/badge.svg)]({workflow})\n\n{demo}\n{end}"
    content = re.sub(
        re.escape(start) + r".*?" + re.escape(end), lambda _: block, content, flags=re.DOTALL
    )
    content = content.replace("OWNER/REPO", args.repository)
    readme.write_text(content, encoding="utf-8")
    print("README links updated. The CI badge reports GitHub's actual workflow status.")
    if not args.app_url:
        print("Run again with --app-url after Streamlit publishes your app.")


if __name__ == "__main__":
    main()
