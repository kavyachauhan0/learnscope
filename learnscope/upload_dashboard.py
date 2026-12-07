"""Simple Streamlit UI for the activity pipeline. No uploads are written to disk."""

import hashlib
import json
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from learnscope.activity import ROOT, analyse, export_pack, read_csv
from learnscope.bi import tableau_url

SAMPLES = {
    "Learning activity": "learning_activity.csv",
    "Fitness check-ins": "fitness_checkins.csv",
    "Game activity": "game_activity.csv",
}


def main():
    st.set_page_config(page_title="LearnScope · Activity analytics", page_icon="◒", layout="wide")
    st.title("◒ LearnScope")
    st.write("Understand participation and returning users from timestamped activity records.")
    expected = json.loads((ROOT / "samples/expected_metrics.json").read_text())
    source = st.sidebar.selectbox("Dataset", [*SAMPLES, "Upload my CSV"])
    uploaded = source == "Upload my CSV"
    if uploaded:
        st.sidebar.caption("UTF-8 CSV · 10 MiB · 100,000 rows maximum")
        file = st.sidebar.file_uploader("Activity CSV", type=["csv"], max_upload_size=10)
        if file is None:
            st.info(
                "Upload activity records with a stable user ID and ISO date/time. Activity type is optional."
            )
            st.stop()
        payload = file.getvalue()
        label = "Your uploaded dataset"
        preset = None
    else:
        payload = (ROOT / "samples" / SAMPLES[source]).read_bytes()
        preset = expected[SAMPLES[source]]
        label = f"{source} · synthetic demonstration data"
    st.caption(label)
    try:
        frame = read_csv(payload)
    except ValueError as error:
        st.error(str(error))
        st.stop()
    if len(frame.columns) < 2:
        st.error("At least two columns are required: user ID and activity timestamp.")
        st.stop()
    columns = frame.columns.tolist()
    mapping = (
        preset["column_mapping"] if preset else {"user_id": columns[0], "timestamp": columns[1]}
    )
    key = hashlib.sha256(payload).hexdigest()[:16]
    with st.sidebar.form(f"mapping-{key}"):
        st.markdown("**Map your columns**")
        user = st.selectbox("User ID column", columns, index=columns.index(mapping["user_id"]))
        timestamp = st.selectbox(
            "Timestamp column", columns, index=columns.index(mapping["timestamp"])
        )
        types = ["(none)", *columns]
        activity_type = st.selectbox(
            "Activity type column", types, index=types.index(mapping.get("activity_type", "(none)"))
        )
        if preset:
            first = date.fromisoformat(preset["observation_start_utc"][:10])
            last = (
                pd.Timestamp(preset["observation_end_exclusive_utc"]) - pd.Timedelta(days=1)
            ).date()
        else:
            candidates = pd.to_datetime(
                frame[timestamp], utc=True, errors="coerce", format="mixed"
            ).dropna()
            first = candidates.min().date() if not candidates.empty else date(2026, 1, 5)
            last = candidates.max().date() if not candidates.empty else date(2026, 2, 15)
        period = st.date_input("Observation period (UTC, inclusive)", value=(first, last))
        st.caption(
            "Specify actual data coverage. The last event alone cannot establish when observation ended."
        )
        submitted = st.form_submit_button("Analyse activity", type="primary")
    if len(period) != 2:
        st.info("Select both observation start and end dates.")
        st.stop()
    settings = (source, key, user, timestamp, activity_type, *period)
    previous = st.session_state.get("activity_result")
    if submitted or (not uploaded and (previous is None or previous[0] != settings)):
        try:
            result = analyse(
                frame,
                user,
                timestamp,
                None if activity_type == "(none)" else activity_type,
                period[0],
                period[1],
            )
            st.session_state.activity_result = (settings, result)
        except ValueError as error:
            st.session_state.pop("activity_result", None)
            st.error(str(error))
            st.stop()
    previous = st.session_state.get("activity_result")
    if previous is None or previous[0] != settings:
        st.info("Confirm the column mapping and observation period, then select Analyse activity.")
        st.stop()
    result = previous[1]
    reports = result["reports"]
    weekly = reports["weekly_activity"]
    eligible = weekly.loc[weekly.returned_next_week.notna()]
    denominator = eligible.active_users.sum()
    rate = eligible.returned_next_week.sum() / denominator if denominator else None
    cards = st.columns(4)
    cards[0].metric("Observed users", f"{result['observed_users']:,}")
    cards[1].metric("Recorded events", f"{result['event_count']:,}")
    cards[2].metric("Complete weeks", result["complete_weeks"])
    cards[3].metric("Weighted next-week return", "Unavailable" if rate is None else f"{rate:.1%}")
    st.caption(
        "Observed users are not total enrolled/registered users. No roster, outcomes or study-time data is assumed."
    )
    if result["omitted_rows"] or result["partial_days_excluded"]:
        st.warning(
            f"Excluded {result['omitted_rows']} rows outside complete weeks; "
            f"{result['partial_days_excluded']} trailing observation days are incomplete."
        )
    overview, retention, activities, bi = st.tabs(
        ["Overview", "Retention", "Activity & changes", "Tableau"]
    )
    with overview:
        plotted = weekly.assign(week=weekly.week_index + 1)
        st.plotly_chart(
            px.line(plotted, x="week", y="active_users", markers=True, title="Weekly active users"),
            width="stretch",
        )
        st.caption(
            "A user counts once per week, regardless of their number of events. Inactive weeks remain visible."
        )
        st.dataframe(plotted, hide_index=True, width="stretch")
    with retention:
        table = reports["weekly_retention"]
        figure = px.line(
            table,
            x="weeks_since_first_activity",
            y="retention_rate",
            markers=True,
            custom_data=["active_users", "eligible_users"],
            title="Active N weeks after first observed activity",
        )
        figure.update_yaxes(tickformat=".0%", range=[0, 1.03])
        figure.update_traces(
            hovertemplate="Offset %{x}: %{y:.1%}<br>%{customdata[0]} / %{customdata[1]} users<extra></extra>"
        )
        st.plotly_chart(figure, width="stretch")
        st.caption(
            "Only cohorts with enough observed follow-up enter each denominator. Users can resume after gaps; this is not survival analysis."
        )
        st.dataframe(table, hide_index=True, width="stretch")
    with activities:
        resources = (
            reports["resource_activity"].groupby("activity_type", as_index=False).event_count.sum()
        )
        st.plotly_chart(
            px.bar(resources, x="activity_type", y="event_count", title="Recorded event types"),
            width="stretch",
        )
        st.write("**How participation changes between adjacent weeks**")
        st.dataframe(
            reports["weekly_movements"].assign(week=lambda data: data.week_index + 1),
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "Paused means absent in this week, not permanent churn. The data describes changes, not their causes."
        )
    with bi:
        st.subheader("Tableau Public")
        st.write("Export the current analysis to build or refresh a Tableau workbook.")
        st.download_button(
            "Download current Tableau data pack",
            export_pack(result, label),
            "learnscope-tableau.zip",
            "application/zip",
        )
        try:
            links = json.loads((ROOT / "bi/tableau.json").read_text())
            default_sample = (
                not uploaded
                and user == mapping["user_id"]
                and timestamp == mapping["timestamp"]
                and activity_type == mapping.get("activity_type", "(none)")
                and tuple(period) == (first, last)
            )
            url = links.get(source, "") if default_sample else ""
            if url:
                embed = tableau_url(url)
                st.link_button("Open matching sample dashboard", url)
                st.iframe(embed, height=850, scrolling=True)
            elif uploaded:
                st.info(
                    "Your upload is analysed privately in this Streamlit session. It is not sent to Tableau. Download the pack and replace the workbook's data locally if you want this analysis in Tableau."
                )
            elif not default_sample:
                st.info(
                    "Your mapping or dates differ from the published sample snapshot. Export this analysis to refresh your workbook, or restore the sample's default settings to view its published dashboard."
                )
            else:
                st.info(
                    "Download the data pack above, extract its CSV files, and upload them to Tableau manually to create your own dashboard. Publishing and embedding sample dashboards in this app is planned as future work."
                )
        except (OSError, ValueError, AttributeError) as error:
            st.warning(f"The Tableau link needs configuration: {error}")
        st.caption(
            "A published Tableau view is a separate snapshot. Streamlit filters/uploads do not automatically refresh it. Tableau Public content is public; publish only data you intend to share."
        )
    with st.expander("Inspect the SQL"):
        name = st.selectbox("SQL report", list(reports))
        st.code((ROOT / "sql" / f"{name}.sql").read_text(), language="sql")
    st.download_button(
        "Download analysis reports",
        export_pack(result, label),
        "learnscope-analysis.zip",
        "application/zip",
    )
    st.caption(
        "Uploads are processed in memory for this session; raw rows and user IDs are excluded from report downloads."
    )
