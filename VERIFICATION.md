# Verification record

Verified locally on 7 December 2026 using Python 3.13.

- 53 pytest tests passed, including the retained warehouse/guardrail suite.
- Ruff checks passed and deployment preflight verified all three samples and the original
  checksummed OULAD bundle.
- Three sample datasets match independent reference counts, retention and user movements.
- Headless Chromium: switched all three samples, uploaded and analysed a custom event CSV,
  downloaded the Tableau pack, opened the Tableau tab; no page errors or Streamlit exceptions.
- Missing IDs, ambiguous dates, duplicate events and invalid mappings are rejected.
- Export checks verify aggregate-only contents and spreadsheet formula protection.

The original real-data warehouse verification is retained: seven dbt models, 38 data tests,
2,292 enrolled learners and 1,582,971 included clicks. Its pipeline is separate from uploads.

Tableau workbook authoring/publishing remains manual. Empty configuration shows a setup
message, not a published workbook.

## Remote verification

The feature release at commit `55ec7c7` passed [GitHub CI](https://github.com/kavyachauhan0/learnscope/actions/runs/47850470105).
After waking [the hosted app](https://learnscope.streamlit.app), headless Chromium verified
the three samples, a synthetic custom upload, the Tableau tab and the ZIP download, with zero
page errors or Streamlit exceptions. No private/user-supplied data was used for this check.
The follow-up adds the edited-sample snapshot guard and records this evidence; its CI result
is available from the repository's current workflow badge.
