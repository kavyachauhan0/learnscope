# Two-minute walkthrough

1. Open LearnScope and select Learning activity. Explain: "Each row is a recorded event.
   Python validates it; DuckDB SQL calculates weekly participation and returns."
2. Show 24 observed users and 164 events. These are synthetic examples, not impact claims.
   Open Inspect the SQL and explain COUNT(DISTINCT user_id) versus COUNT(*).
3. Open Retention. Its denominator includes only users with enough observation time.
   A person can return after a gap, so the line need not always decrease.
4. Select Fitness check-ins, then Game activity: mappings and complete-week periods change.
5. Select Upload my CSV, upload an event log, confirm its column mapping and actual observation
   period, then Analyse activity. This accepts activity datasets, not every arbitrary CSV.
6. Open Tableau. Export the current results. Published sample workbooks appear after you add
   their actual view URLs. Explain that Tableau snapshots do not automatically refresh for
   uploads; native Streamlit charts do.

## Code to understand

- streamlit_app.py: entrypoint; learnscope/upload_dashboard.py: interface and session state.
- learnscope/activity.py: parsing, validation, in-memory SQL and aggregate export.
- sql/: four fixed reports. User-controlled values never become executable SQL.
- learnscope/bi.py and bi/tableau.json: validated sample dashboard URLs.
- tests/test_activity.py: independent sample answers and invalid-input checks.
- dbt/models/: separate original OULAD warehouse, not a hidden dependency of uploads.

Observed users are not enrolled users. Paused means absent this week, not permanent churn.
The app describes activity; it does not explain causation, predict outcomes or train models.
