# LearnScope: remaining publishing steps

## What is complete

The standalone project is at **C:\LearnScope**. The dashboard, cohort and weekly retention
views, validated reports, dbt model tests, generated dbt docs, screenshots, README, deployment
preflight and GitHub Actions workflow are implemented and locally verified.

Prepared repository destination: **https://github.com/kavyachauhan0/LearnScope**

CI: **https://github.com/kavyachauhan0/LearnScope/actions/workflows/ci.yml**

The README badge reports the actual GitHub workflow result. It does not use a static green
image. Public Streamlit publishing is a separate account-based step; no live app URL is claimed
until that step completes.

## Prerequisite: approve public repository publishing

The local release and commit are ready, but the repository has **not** been published.
Automatic approval review rejected public publishing because the deployment request did not
explicitly authorise exporting the source and artifacts publicly. Approve publication to
`kavyachauhan0/LearnScope` if you want the agent to finish that step and verify GitHub CI.

The reviewed payload is the project code, SQL/dbt definitions, tests/workflow, attributed
aggregate demo CSVs/metadata, documentation and screenshots. It excludes virtual environments,
raw archives, the local database, caches, backups and secrets. If you prefer to publish it
yourself after reviewing `git ls-files`, use:

```powershell
Set-Location C:\LearnScope
gh repo create kavyachauhan0/LearnScope --public --source . --remote origin --push
```

Then wait for **Actions → LearnScope CI** to pass before continuing. Do not claim the badge is
green or the app is live until those external steps actually complete.

## 1. Deploy on Streamlit Community Cloud

1. Open **https://share.streamlit.io/** and sign in with GitHub.
2. If needed, connect/authorise the `kavyachauhan0` GitHub account.
3. Choose **Create app** and enter:

   | Field | Value |
   |---|---|
   | Repository | `kavyachauhan0/LearnScope` |
   | Branch | `main` |
   | Main file | `streamlit_app.py` |
   | Python, under Advanced settings | `3.13` |
   | Secrets | Leave empty |

4. Deploy and wait for the app to start. `requirements.txt` and `.streamlit/config.toml` are
   already at the repository root. Keep **all** of `demo/`, including `manifest.json`, in Git.
5. Check all three tabs, the weekly retention line, week filter, SQL inspection and report ZIP.
6. Copy the resulting `https://...streamlit.app` URL. Only then is there a public dashboard link
   for your resume.

The app uses the small, attributed aggregate reports. It needs no raw source download, local
warehouse, dbt installation, API key, database credentials or billing account at runtime.
Community Cloud apps can sleep when inactive and are subject to resource limits.

Reference: [Streamlit deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

## 2. Add your actual app URL

From PowerShell, substitute the real URL:

```powershell
Set-Location C:\LearnScope
& ./.venv/Scripts/python.exe scripts/configure_release.py --repository kavyachauhan0/LearnScope --app-url https://YOUR-ACTUAL-APP.streamlit.app
git add README.md
git commit -m "Add live LearnScope dashboard link"
git push
```

If authentication is requested, use `gh auth login --hostname github.com --web`. Do not paste a
token into chat or commit credentials. The same public app URL belongs on your resume.

Suggested resume text after the link works:

> Built a deployed learning-analytics dashboard using Python, SQL, DuckDB and dbt, with validated
> data contracts, cohort retention, automated tests and CI on real Open University activity data.

## 3. Run or verify locally

```powershell
Set-Location C:\LearnScope
& ./.venv/Scripts/python.exe -m learnscope.release_check
& ./.venv/Scripts/python.exe -m streamlit run streamlit_app.py
```

On a new machine, clone the repository, install Python 3.13, create `.venv`, and install
`requirements-dev.txt` as shown in the README. Recreate the virtual environment if moving to a
different machine. No account is needed for local dashboard use.

## 4. Rebuild the warehouse and inspect actual dbt docs

```powershell
& ./.venv/Scripts/python.exe -m learnscope.pipeline --bundle-demo
& ./.venv/Scripts/python.exe -m learnscope.dbt_docs
& ./.venv/Scripts/python.exe -m http.server 8766 --bind 127.0.0.1 --directory output/dbt-docs
```

Open **http://127.0.0.1:8766/** and click **View Lineage Graph**. The generated site is local;
its screenshot is in the README. `output/dbt-docs/` contains the actual manifest, catalog and
self-contained `static_index.html`. The source archive is cached in `.cache/oulad.zip`.

If a download is blocked, get the unchanged archive from the official UCI dataset page and save
it there. If a report fails an integrity check, rebuild the full bundle instead of editing CSVs.
Keep `.gitattributes`: it prevents Git's line-ending conversion from changing checksummed reports.

## 5. Optional Tableau / Power BI workbook

The Streamlit app is already complete. To add a BI presentation, use `TABLEAU_GUIDE.md` and the
exported CSVs as separate sources. For the new retention chart, plot **Weeks Since First
Activity** against **Retention Rate**, format the y-axis as a percentage, and include Eligible
Learners and Eligible Cohorts in the tooltip. Publish the workbook through your own account and
add its link beside the Streamlit link. No native BI workbook or automatic embedding is claimed.

## 6. Explain the project

Read `DEMO_SCRIPT.md` for the two-minute walkthrough and `INTERVIEW_NOTES.md` for the SQL and
metric decisions. Read `GUARDRAILS.md` for validation and statistical limitations. The project
uses full historical rebuilds; no incremental models, scheduled jobs, survival analysis, ML
training or LLM work is required.
