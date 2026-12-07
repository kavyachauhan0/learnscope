# Tableau setup: your remaining manual work

Tableau Public was chosen because it supports a free public portfolio and embedding.
Tableau and Power BI both occur in entry-level roles; this does not claim Tableau is
universally the most valued tool.

References: [Tableau Public](https://help.tableau.com/current/pro/desktop/en-us/public_faq.htm),
[example India BIE internship](https://www.amazon.jobs/en/jobs/10498165/business-intelligence-engineer-intern-2027).

## 1. Export a sample analysis

Open LearnScope, choose Learning activity, and open the Tableau tab. Download the current
Tableau data pack. Extract it to a folder called `learning/`. Repeat later for fitness and
game if you want all three sample dashboards published.

There are four reporting CSVs and an analysis.json provenance file. No raw user IDs are
included. Use each aggregate table as a **separate data source**. Joining them would
multiply totals because their grains differ.

## 2. Create a Tableau Public workbook

Create your own Tableau Public account and use Public Edition or web authoring.
Connect to the exported CSVs and create three sheets:

| Sheet | Source | Fields |
|---|---|---|
| Weekly participation | weekly_activity.csv | week_index on Columns, SUM(active_users) on Rows, Line |
| Retention | weekly_retention.csv | weeks_since_first_activity on Columns, AVG(retention_rate) on Rows, Line |
| Activity types | resource_activity.csv | activity_type on Rows, SUM(event_count) on Columns, Bar |

Display teaching weeks as `week_index + 1`. Format retention as a percentage and include
active_users and eligible_users in its tooltip. Do not sum percentages. For a baseline KPI,
use the observed_users value from analysis.json; do not sum distinct users across weeks.

Combine those sheets into one dashboard. Give it a clear title and label the sample synthetic.
You can add a fourth sheet from weekly_movements.csv for stayed/paused/first_active/resumed.
Check chart totals against the app before publishing.

## 3. Publish and copy the view URL

Save the workbook to Tableau Public. Copy a view URL in this form:

    https://public.tableau.com/views/YourWorkbook/YourDashboard

For other samples, save a copy of the workbook, change the CSV connections to the other
sample's export folder, verify it, and publish under a different workbook name.

Tableau Public content and its underlying data are public. Only publish these synthetic
samples or other data you have decided is suitable for public sharing.

## 4. Connect it to LearnScope

Edit bi/tableau.json. Replace the empty value for the relevant sample with its view URL:

```json
{
  "Learning activity": "https://public.tableau.com/views/YourWorkbook/YourDashboard",
  "Fitness check-ins": "",
  "Game activity": ""
}
```

Keep empty values for unpublished workbooks. Never put a placeholder/fake URL in the config.
Commit and push bi/tableau.json. Streamlit will redeploy and show the link and embedded
dashboard for that sample. An Open dashboard button remains available if the embed is blocked
by your browser or Tableau settings. No account credentials belong in this JSON file.

The embedded view appears only with the sample's original mappings and observation dates.
Changing those settings shows an export message so a different analysis is not mislabelled.

## 5. Custom uploads

Uploaded data are analysed immediately by Streamlit, but are not automatically sent to
Tableau. Download the current data pack, replace the workbook data locally, and verify the
results. You may keep that workbook private on your own machine. Do not expect Streamlit
filters or subsequent uploads to refresh a separately published Tableau workbook.

This is a real limitation of the simple free integration, not an automatic live BI pipeline.
Streamlit's Plotly charts are the immediate visualisation for every supported upload.

## 6. Save evidence in GitHub

Save your authored workbook under bi/workbooks/ (a .twbx file) and a screenshot under docs/.
Add the published dashboard link to the README. Only claim Tableau authoring on your resume
after you have built and checked the workbook. No .twbx workbook is claimed to exist yet.

Commands from your project folder after completing the workbook:

    git add bi docs README.md
    git commit -m "Add published Tableau sample dashboard"
    git push
