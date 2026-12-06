"""LearnScope's account-free, CPU-only portfolio dashboard."""

from __future__ import annotations

import io
import json
import zipfile
from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from learnscope.analytics import (
    RESOURCE_LABELS,
    investigate_week,
    load_bundle,
    observations,
    selected_weeks,
    transition_return,
)
from learnscope.contracts import contract_demo
from learnscope.data import SOURCE_PAGE
from learnscope.guardrails import REPORT_FILES
from learnscope.statistics import outcome_statistics

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="LearnScope · Learning analytics", page_icon="◒", layout="wide")
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html, body, [class*="css"], [data-testid="stApp"] {font-family:'DM Sans',sans-serif;}
h1,h2,h3 {font-family:'Manrope',sans-serif;letter-spacing:-.035em;}
.block-container {max-width:1440px;padding-top:3.4rem;padding-bottom:3rem;}
[data-testid="stSidebar"] {background:#edf2f0;border-right:1px solid #dce5df;}
[data-testid="stMetric"] {background:#fff;border:1px solid #dfe7e1;border-radius:14px;padding:20px 22px;}
[data-testid="stMetricLabel"] {color:#5c6d65;font-size:13px;}
[data-testid="stMetricValue"] {color:#183e30;font-family:'Manrope',sans-serif;}
[data-baseweb="tab-list"] {gap:25px;border-bottom:1px solid #dce5df;}
[data-baseweb="tab"] {padding:10px 0;font-size:15px;}
.eyebrow {color:#547766;letter-spacing:.16em;font-size:11px;font-weight:700;margin:0 0 10px;}
.hero {display:flex;align-items:center;justify-content:space-between;gap:16px;margin:8px 0 20px;}
.hero h1 {margin:0;font-size:42px;color:#163b2d;line-height:1.2;}
.hero p {color:#68776f;margin:10px 0 0;font-size:15px;}
.badge {background:#e5efe7;border:1px solid #ccdfcf;border-radius:20px;padding:7px 13px;
color:#315e42;font-size:12px;white-space:nowrap;}
.note {padding:15px 18px;border-left:3px solid #78957b;background:#eaf0e9;
border-radius:0 8px 8px 0;color:#445a4a;font-size:13px;margin:12px 0 24px;}
.finding {background:white;border:1px solid #dfe7e1;border-radius:12px;padding:17px 19px;
margin-bottom:10px;color:#42594b;font-size:14px;line-height:1.65;}
.footer {border-top:1px solid #dfe7e1;margin-top:25px;padding-top:16px;color:#78847b;font-size:12px;}
@media(max-width:700px){.hero{display:block}.hero h1{font-size:32px}.badge{display:inline-block;margin-top:12px}}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def read_bundle(folder: str, fingerprint: str) -> dict:
    return load_bundle(Path(folder))


def chart_style(figure, height=320):
    figure.update_layout(
        height=height,
        margin=dict(l=15, r=15, t=20, b=30),
        font=dict(family="DM Sans, sans-serif", size=12, color="#596b60"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white"),
        legend_title_text="",
        legend=dict(orientation="h", y=-0.2),
    )
    figure.update_xaxes(showgrid=False, zeroline=False)
    figure.update_yaxes(gridcolor="#e4eae4", zeroline=False)
    return figure


with st.sidebar:
    st.markdown("### ◒ LearnScope")
    st.caption("A clearer view of learning.")
    st.divider()
    local_ready = (ROOT / "output" / "metadata.json").exists()
    source_options = ["Bundled real-data demo"] + (["Latest local build"] if local_ready else [])
    source = st.selectbox("Dataset", source_options)
    folder = ROOT / ("output" if source == "Latest local build" else "demo")

if not (folder / "metadata.json").exists():
    st.title("LearnScope")
    st.info("Build the course dataset to get started. No account or API key is required.")
    st.code("python -m learnscope.pipeline --bundle-demo", language="shell")
    st.stop()

try:
    fingerprint = ":".join(
        str(path.stat().st_mtime_ns) for path in sorted(folder.glob("*.csv"))
    ) + str((folder / "metadata.json").stat().st_mtime_ns)
    if (folder / "manifest.json").exists():
        fingerprint += str((folder / "manifest.json").stat().st_mtime_ns)
    bundle = read_bundle(str(folder), fingerprint)
except (OSError, ValueError, KeyError, pd.errors.ParserError) as error:
    st.error(f"The reporting bundle could not be read: {error}")
    st.stop()

metadata = bundle["metadata"]
last_week = metadata["validation"]["complete_weeks"] - 1
with st.sidebar:
    st.markdown("**Course offering**")
    st.write(f"{metadata['module']} · {metadata['presentation']}")
    st.caption("Anonymised Open University module code.")
    visible_range = st.slider("Teaching weeks", 1, last_week + 1, (1, last_week + 1))
    start, end = visible_range[0] - 1, visible_range[1] - 1
    st.caption("Each week is seven days from course start. Partial final weeks are excluded.")
    st.divider()
    st.markdown("**Inside the project**")
    st.caption("Python · pandas · SQL · DuckDB\ndbt · SciPy · Pandera · Plotly")
    st.markdown(
        f"[Dataset source]({SOURCE_PAGE}) · [Research paper](https://doi.org/10.1038/sdata.2017.171)"
    )
    st.caption("Historical data · no live tracking · no trained model")

st.markdown(
    f"""
<div class="eyebrow">LEARNING ANALYTICS / {escape(str(metadata["module"]))} · {escape(str(metadata["presentation"]))}</div>
<div class="hero"><div><h1>Every week tells a story.</h1>
<p>Explore participation, returning learners, and the resources they use.</p></div>
<span class="badge">● Real Open University data</span></div>
""",
    unsafe_allow_html=True,
)

weekly = selected_weeks(bundle, start, end)
rate = transition_return(weekly)
enrolled = metadata["summary"]["enrolled_learners"]
cards = st.columns(4)
cards[0].metric("Enrolled learners", f"{enrolled:,}")
cards[1].metric("Average weekly active", f"{weekly.active_learners.mean():,.0f}")
cards[2].metric("Next-week return", "—" if rate is None else f"{rate:.1%}")
cards[3].metric("Recorded resource clicks", f"{int(weekly.clicks.sum()):,}")
st.caption(
    f"Weeks {start + 1}–{end + 1} · Enrolment is the fixed course baseline. "
    "Return uses adjacent selected weeks, weighted by active learners. "
    + ("Select at least two weeks to calculate return." if start == end else "")
)

engagement_tab, investigation_tab, resources_tab = st.tabs(
    ["Participation & retention", "Investigate a week", "Resources & statistics"]
)

with engagement_tab:
    left, right = st.columns([1.65, 1])
    plotted = weekly.assign(week=weekly.course_week + 1)
    with left:
        st.subheader("The participation rhythm")
        figure = go.Figure(
            go.Scatter(
                x=plotted.week,
                y=plotted.active_learners,
                mode="lines+markers",
                line=dict(color="#286448", width=3),
                marker=dict(size=5),
                fill="tozeroy",
                fillcolor="rgba(89,133,88,.12)",
                hovertemplate="Week %{x}<br>%{y:,} active learners<extra></extra>",
            )
        )
        figure.update_layout(xaxis_title="Teaching week", yaxis_title="Active learners")
        st.plotly_chart(chart_style(figure), width="stretch")
    with right:
        st.subheader("Who comes back next week?")
        returning = plotted.loc[plotted.course_week < end]
        figure = px.bar(
            returning,
            x="week",
            y="next_week_return_rate",
            color_discrete_sequence=["#8ba57b"],
            labels={"week": "From teaching week", "next_week_return_rate": "Return rate"},
        )
        figure.update_yaxes(tickformat=".0%", range=[0, 1])
        figure.update_traces(hovertemplate="From week %{x}<br>%{y:.1%} return<extra></extra>")
        st.plotly_chart(chart_style(figure), width="stretch")

    st.subheader("Who is active N weeks after their first week?")
    retention = bundle["weekly_retention"]
    if retention.empty:
        st.info("No recorded positive activity is available for a retention comparison.")
    else:
        figure = px.line(
            retention,
            x="weeks_since_first_activity",
            y="retention_rate",
            markers=True,
            color_discrete_sequence=["#286448"],
            custom_data=["active_learners", "eligible_learners", "eligible_cohorts"],
            labels={
                "weeks_since_first_activity": "Weeks after first observed activity",
                "retention_rate": "Share active at this offset",
            },
        )
        figure.update_yaxes(tickformat=".0%", range=[0, 1.03])
        figure.update_traces(
            hovertemplate=(
                "Offset %{x}: %{y:.1%}<br>%{customdata[0]:,} / %{customdata[1]:,} learners"
                "<br>%{customdata[2]:,} eligible cohorts<extra></extra>"
            )
        )
        st.plotly_chart(chart_style(figure, 290), width="stretch")
    st.caption(
        "Full-course view. At offset N, only first-active-week cohorts with N observed follow-up "
        "weeks enter the denominator. Learners may return after a gap, so this curve need not "
        "decrease every week. Hover for the changing denominator."
    )
    st.subheader("First-active-week cohorts")
    st.caption(
        "Each row groups learners by their first recorded active teaching week. "
        "Values show the share active again at each offset. Blank cells are unobserved future "
        "weeks, not zero retention. This chart uses the full course period."
    )
    cohorts = bundle["cohort_retention"]
    cohort_sizes = cohorts.groupby("cohort_week").cohort_size.first()
    small_cohorts = cohort_sizes.loc[cohort_sizes < 10]
    if not small_cohorts.empty:
        show_small = st.checkbox("Show small cohorts (fewer than 10 learners)", value=False)
        st.caption(
            f"{len(small_cohorts)} small cohorts {'shown' if show_small else 'hidden'}: "
            "a few learners can produce large percentage swings. Full counts remain in exports."
        )
        if not show_small:
            cohorts = cohorts.loc[~cohorts.cohort_week.isin(small_cohorts.index)]
    matrix = cohorts.pivot(
        index="cohort_week", columns="weeks_since_first_activity", values="retention_rate"
    )
    sizes = cohorts.groupby("cohort_week").cohort_size.first()
    figure = go.Figure(
        go.Heatmap(
            z=matrix.values,
            x=list(matrix.columns),
            y=[f"Week {int(week) + 1} · n={int(sizes.loc[week]):,}" for week in matrix.index],
            colorscale=[[0, "#f1f4ed"], [0.35, "#c1d1ab"], [0.7, "#72986a"], [1, "#285d40"]],
            zmin=0,
            zmax=1,
            colorbar=dict(tickformat=".0%", thickness=10),
            hoverongaps=False,
            hovertemplate="%{y}<br>Offset %{x}: %{z:.1%} active<extra></extra>",
        )
    )
    figure.update_layout(xaxis_title="Weeks since first recorded activity")
    figure.update_yaxes(autorange="reversed", showgrid=False)
    st.plotly_chart(chart_style(figure, height=420), width="stretch")
    st.subheader("Three observations to investigate")
    for finding in observations(bundle, start, end):
        st.markdown(f'<div class="finding">{escape(finding)}</div>', unsafe_allow_html=True)

with investigation_tab:
    st.subheader("What changed this week?")
    st.caption(
        "Choose a destination week to compare with its preceding week. "
        "This investigation is independent of the sidebar's overview range."
    )
    transitions = bundle["weekly_transitions"]
    week_options = transitions.course_week.astype(int).tolist()
    default_week = int(
        transitions.loc[
            (transitions.currently_active - transitions.previously_active).idxmin(), "course_week"
        ]
    )
    investigation_week = st.selectbox(
        "Investigate teaching week",
        week_options,
        index=week_options.index(default_week),
        format_func=lambda week: f"Week {week + 1} compared with week {week}",
    )
    investigation = investigate_week(bundle, investigation_week)
    movement = investigation["movement"]
    movements = st.columns(4)
    movements[0].metric("Stayed active", f"{movement['stayed_active']:,}")
    movements[1].metric("Paused this week", f"{movement['paused']:,}")
    movements[2].metric("First recorded activity", f"{movement['first_active']:,}")
    movements[3].metric("Resumed activity", f"{movement['resumed']:,}")
    st.markdown(
        f"**{movement['previously_active']:,} → {movement['currently_active']:,} active learners** "
        f"({movement['net_active_change']:+,}). "
        f"The change reconciles: {movement['first_active']:,} first-active + "
        f"{movement['resumed']:,} resumed − {movement['paused']:,} paused."
    )
    left, right = st.columns(2)
    with left:
        st.markdown("**Learner movements**")
        figure = go.Figure(
            go.Sankey(
                arrangement="fixed",
                node=dict(
                    label=[
                        f"Active in week {investigation_week}",
                        f"Inactive in week {investigation_week}",
                        f"Active in week {investigation_week + 1}",
                        f"Inactive in week {investigation_week + 1}",
                    ],
                    color=["#286448", "#b4c1b3", "#658963", "#d1d8cd"],
                    x=[0.01, 0.01, 0.99, 0.99],
                    y=[0.15, 0.7, 0.15, 0.7],
                    pad=30,
                    thickness=16,
                ),
                link=dict(
                    source=[0, 0, 1, 1],
                    target=[2, 3, 2, 3],
                    value=[
                        movement["stayed_active"],
                        movement["paused"],
                        movement["first_active"] + movement["resumed"],
                        movement["inactive_both"],
                    ],
                    color=[
                        "rgba(40,100,72,.40)",
                        "rgba(180,144,83,.35)",
                        "rgba(101,137,99,.35)",
                        "rgba(190,200,183,.25)",
                    ],
                    customdata=[
                        "Stayed active",
                        "Paused",
                        "First active or resumed",
                        "Inactive in both",
                    ],
                    hovertemplate="%{customdata}: %{value:,} learners<extra></extra>",
                ),
            )
        )
        st.plotly_chart(chart_style(figure, 340), width="stretch")
    with right:
        st.markdown("**Which resource activity changed?**")
        changes = investigation["resource_changes"].copy()
        changes["direction"] = changes.click_change.map(
            lambda value: "Increase" if value >= 0 else "Decrease"
        )
        figure = px.bar(
            changes,
            x="click_change",
            y="resource_label",
            color="direction",
            orientation="h",
            color_discrete_map={"Increase": "#658963", "Decrease": "#b49b67"},
            labels={"click_change": "Change in recorded clicks", "resource_label": ""},
            custom_data=["previous_clicks", "current_clicks"],
        )
        figure.update_traces(
            hovertemplate=(
                "%{y}<br>Previous: %{customdata[0]:,}<br>Current: %{customdata[1]:,}"
                "<br>Change: %{x:+,}<extra></extra>"
            )
        )
        st.plotly_chart(chart_style(figure, 340), width="stretch")
    st.caption(
        "Paused means no positive recorded clicks in the destination week, not permanent dropout. "
        "Resource changes decompose click totals, not the causes of learner movements. "
        "Check course schedules and assessment timing before proposing explanations."
    )
    with st.expander("Inspect the comparison and take the evidence away"):
        st.dataframe(investigation["resource_changes"], hide_index=True, width="stretch")
        st.code((ROOT / "dbt/models/weekly_transitions.sql").read_text(), language="sql")
        st.download_button(
            "Download week investigation",
            json.dumps(
                {
                    "module": metadata["module"],
                    "presentation": metadata["presentation"],
                    "movement": movement,
                    "resource_changes": investigation["resource_changes"].to_dict(orient="records"),
                },
                indent=2,
            ),
            f"learnscope-week-{investigation_week + 1}.json",
            "application/json",
        )

with resources_tab:
    left, right = st.columns(2)
    resources = bundle["resource_usage"]
    resources = resources.loc[resources.course_week.between(start, end)]
    grouped = resources.groupby("activity_type", as_index=False).clicks.sum()
    grouped = grouped.sort_values("clicks", ascending=True)
    grouped["resource_label"] = grouped.activity_type.map(RESOURCE_LABELS).fillna(
        grouped.activity_type
    )
    with left:
        st.subheader("Where activity happens")
        st.caption(f"Recorded clicks by resource type · weeks {start + 1}–{end + 1}")
        figure = px.bar(
            grouped,
            x="clicks",
            y="resource_label",
            orientation="h",
            color_discrete_sequence=["#658963"],
            labels={"clicks": "Recorded clicks", "resource_label": ""},
        )
        st.plotly_chart(chart_style(figure, height=400), width="stretch")
    with right:
        st.subheader("Participation and course outcomes")
        st.caption("Full-course results by observed engagement band; unaffected by week filter.")
        outcomes = bundle["outcome_comparison"].copy()
        outcomes["share"] = outcomes.learners / outcomes.groupby(
            "engagement_band"
        ).learners.transform("sum")
        figure = px.bar(
            outcomes,
            y="engagement_band",
            x="share",
            orientation="h",
            color="final_result",
            category_orders={
                "engagement_band": [
                    "No recorded activity",
                    "01-04 active weeks",
                    "05-12 active weeks",
                    "13+ active weeks",
                ]
            },
            color_discrete_map={
                "Distinction": "#2a6147",
                "Pass": "#92b181",
                "Fail": "#c5ae78",
                "Withdrawn": "#d9ded5",
            },
            custom_data=["learners"],
            labels={"engagement_band": "", "share": "Share of learners", "final_result": "Outcome"},
        )
        figure.update_xaxes(tickformat=".0%")
        figure.update_yaxes(autorange="reversed")
        figure.update_traces(
            hovertemplate="%{y}<br>%{x:.1%} · %{customdata[0]} learners<extra></extra>"
        )
        st.plotly_chart(chart_style(figure, height=400), width="stretch")
    st.markdown(
        '<div class="note">More clicks do not establish better learning. The outcome comparison '
        "is descriptive: withdrawal, course design, and other factors can affect both activity "
        "and results. There is no grade prediction or individual risk scoring.</div>",
        unsafe_allow_html=True,
    )
    st.subheader("How strong is the observed association?")
    st.caption(
        "One exploratory full-course analysis: engagement band versus pass/distinction or "
        "fail/withdrawn. Statistical association does not identify an intervention effect."
    )
    stats = outcome_statistics(bundle["outcome_comparison"])
    for warning in stats["warnings"]:
        st.caption(warning)
    if stats["status"] == "computed":
        stats_cards = st.columns(3)
        stats_cards[0].metric("Learners in the comparison", f"{stats['total_learners']:,}")
        stats_cards[1].metric("Association · Cramér’s V", f"{stats['cramers_v']:.3f}")
        stats_cards[2].metric(
            "Exploratory p-value",
            "<0.001" if stats["p_value"] < 0.001 else f"{stats['p_value']:.3f}",
        )
        band_rates = pd.DataFrame(stats["bands"])
        band_rates["above"] = band_rates.ci_high - band_rates.pass_share
        band_rates["below"] = band_rates.pass_share - band_rates.ci_low
        figure = px.scatter(
            band_rates,
            x="pass_share",
            y="engagement_band",
            error_x="above",
            error_x_minus="below",
            custom_data=["learners", "passed"],
            color_discrete_sequence=["#286448"],
            labels={
                "pass_share": "Observed pass/distinction share · 95% Wilson interval",
                "engagement_band": "",
            },
        )
        figure.update_traces(
            marker_size=10,
            hovertemplate=(
                "%{y}<br>%{x:.1%} pass/distinction<br>%{customdata[1]:,} / %{customdata[0]:,} learners"
                "<extra></extra>"
            ),
        )
        figure.update_xaxes(range=[0, 1], tickformat=".0%")
        st.plotly_chart(chart_style(figure, 290), width="stretch")
        with st.expander("Statistical assumptions and calculation details"):
            st.write(stats["interpretation"])
            st.caption(
                "Cramér’s V ranges from 0 to 1 and describes association strength, not predictive "
                "accuracy. Bands use full-course activity, so this is not an early-warning model. "
                "Small expected counts trigger a reproducible Monte Carlo test. "
                "No experiment or causal conclusion is implied."
            )
            st.json({key: value for key, value in stats.items() if key != "bands"})
    else:
        st.info("The selected dataset does not have enough outcome variation for this test.")

with st.expander("Metric definitions, SQL & verification"):
    st.markdown("""
| Metric | Definition |
|---|---|
| Active learner | At least one positive resource click in a complete seven-day teaching week. |
| Participation | Active learners / all enrolled learners in this offering. |
| Next-week return | Learners active in both adjacent weeks / learners active in the first week. |
| Headline return | Sum of returning learner-week observations / sum of eligible active learner-week observations. |
| Cohort retention | Active learners at an offset / size of the first-active-week cohort. |
| Recorded clicks | Sum of recorded positive interactions; not time spent studying. |

The weekly calendar includes inactive weeks. Pre-course days and the partial final week are
excluded. Enrolment is a fixed baseline, including learners who later withdraw. Outcome charts
use final labels and the full observation period. Zero-click rows do not imply activity.
""")
    selected_model = st.selectbox(
        "Inspect the actual SQL model",
        [
            "weekly_engagement",
            "cohort_retention",
            "weekly_retention",
            "resource_usage",
            "learner_summary",
            "stg_activity",
            "weekly_transitions",
        ],
    )
    st.code((ROOT / "dbt" / "models" / f"{selected_model}.sql").read_text(), language="sql")
    st.json(
        {"source_validation": metadata["validation"], "metric_checks": metadata["verification"]}
    )

with st.expander("Data contracts · inspect a controlled failure"):
    st.caption(
        "Pandera contracts run on all four real source tables before publication. "
        "The optional demonstration below uses three explicitly synthetic rows. "
        "It never changes the real dataset."
    )
    st.json(metadata["validation"].get("contracts", {}))
    if st.button("Run synthetic contract demonstration"):
        example, failures = contract_demo()
        st.write("Synthetic input: duplicate learner ID and an invalid outcome.")
        st.dataframe(example, hide_index=True, width="stretch")
        st.error(f"Publication blocked: {len(failures)} reported contract failures.")
        st.dataframe(failures, hide_index=True, width="stretch")
        st.download_button(
            "Download demonstration failure report",
            failures.to_csv(index=False),
            "synthetic-contract-failures.csv",
            "text/csv",
        )

with st.expander("Download the Tableau-ready reporting tables"):
    st.caption("Exports cover the full course period. Apply any desired filters in your BI tool.")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        # Export exactly the bytes that passed integrity and reconciliation checks.
        # Never glob a directory that might contain raw or unrelated CSVs.
        for filename in REPORT_FILES:
            archive.writestr(filename, bundle["_snapshot"][filename])
    st.download_button(
        "Download reporting bundle", buffer.getvalue(), "learnscope-reports.zip", "application/zip"
    )
    st.dataframe(weekly, hide_index=True, width="stretch")

st.markdown(
    '<div class="footer">LearnScope · Historical learning analytics · '
    "OULAD / Kuzilek, Hlosta & Zdrahal / The Open University · CC BY 4.0</div>",
    unsafe_allow_html=True,
)
