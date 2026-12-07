# LearnScope manual checklist

## Application

The sample selector, custom CSV mapping, validation, SQL analyses, charts and Tableau
integration tab are implemented. No API keys or database connections are needed.

Open https://learnscope.streamlit.app after GitHub CI and Streamlit's redeployment finish.
Use Python 3.13 and entrypoint streamlit_app.py if recreating the deployment.

If Community Cloud shows "This app has gone to sleep", click "Yes, get this app back up!".
Allow a few minutes. If it does not start, sign in with the GitHub account that owns the
deployment, open your Streamlit workspace, select LearnScope, and use Manage app > Reboot.
Confirm the repository is kavyachauhan0/learnscope, branch main, file streamlit_app.py.

## Your manual BI work

Follow BI_MANUAL_STEPS.md to author and publish the Tableau Public workbooks. Set only real
published view URLs in bi/tableau.json, then commit/push them. Until then, the Tableau tab
honestly shows a setup message and offers the current analysis export.

## Uploads

Use a UTF-8 CSV with a consistent user identifier and ISO timestamp. Activity type is optional.
Select the correct columns and actual observation period, then click Analyse activity.
The last event does not prove that observation ended. Rows outside complete selected weeks
are excluded with counts shown. Limits are 10 MiB, 100,000 rows, 10,000 users and 50 event types.
No enrolment totals or outcomes are inferred from activity alone.

## Local run

    python -m venv .venv
    .venv/Scripts/python.exe -m pip install -r requirements-dev.txt
    .venv/Scripts/python.exe -m streamlit run streamlit_app.py

The original OULAD dbt pipeline is retained for learning and reproducibility; it is separate
from the runtime upload SQL. See docs/OULAD_CASE_STUDY.md and dbt/models/.
