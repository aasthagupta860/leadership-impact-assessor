
import streamlit as st
import pandas as pd

from src.data_loader import load_data
from src.data_validator import validate_data
from src.impact_calculations import (
    calculate_360_impact,
    calculate_difference_in_differences,
    calculate_kpi_impact,
    calculate_kpi_difference_in_differences,
)
from src.application_calculations import calculate_application_impact
from src.evidence_ladder import calculate_evidence_ladder
from src.roi_calculations import calculate_roi
from src.ai_summary import (
    generate_sponsor_summary,
    record_human_decision
)
import csv
from pathlib import Path
from datetime import datetime, timezone


st.set_page_config(
    page_title="Leadership Programme Impact Assessor",
    page_icon="📊",
    layout="wide"
)


@st.cache_data
def get_data():
    return load_data()


def safe_number(value, decimals=1):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}"


st.title("Leadership Programme Impact Assessor")
st.caption(
    "Evidence-led assessment of leadership programme outcomes "
    "across BFSI, Energy and Defence."
)

try:
    data = get_data()
except Exception as error:
    st.error(f"Unable to load project data: {error}")
    st.stop()


# Run calculations
issues = validate_data(data)
impact_360 = calculate_360_impact(data)
did_360 = calculate_difference_in_differences(data)
kpi_impact = calculate_kpi_impact(data)
kpi_did = calculate_kpi_difference_in_differences(data)
application_impact = calculate_application_impact(data)
evidence = calculate_evidence_ladder(data)
roi = calculate_roi(data)


# Role selector
selected_role = st.sidebar.selectbox(
    "Select role",
    [
        "Sponsor",
        "Programme lead",
        "Participant"
    ]
)

# Sector selector
sectors = ["BFSI", "Energy", "Defence"]

selected_sector = st.sidebar.selectbox(
    "Select sector",
    sectors
)

participants = data["participants"].drop_duplicates(
    subset="participant_id"
)
if selected_role == "Participant":
    
    participant_ids = sorted(
        participants["participant_id"].dropna().unique()
    )

    selected_participant = st.sidebar.selectbox(
        "Select participant ID",
        participant_ids
    )

    participant_record = participants[
        participants["participant_id"] == selected_participant
    ]

    if participant_record.empty:
        st.error("Participant not found.")
        st.stop()

sector_people = participants[
    participants["sector"] == selected_sector
]

programme = sector_people[
    sector_people["group"] == "programme"
]

waitlist = sector_people[
    sector_people["group"] == "waitlist"
]

completed = (
    programme["status"].astype(str).str.lower() == "completed"
).sum()

dropped = (
    programme["status"].astype(str).str.lower() == "dropped"
).sum()


# Participant view
if selected_role == "Participant":

    st.header("My individual progress")

    participant_id = selected_participant

    # Get the participant's own record
    person = participants[
        participants["participant_id"] == participant_id
    ].iloc[0]

    st.write(f"Participant ID: {participant_id}")
    st.write(f"Sector: {person['sector']}")

    # Individual 360-degree feedback
    st.subheader("Leadership behaviour progress")

    person_360 = data["ratings_360"][
        data["ratings_360"]["participant_id"] == participant_id
    ].copy()

    if not person_360.empty:

        person_360["change"] = (
            person_360["day90_mean"]
            - person_360["baseline_mean"]
        )

        st.dataframe(
            person_360[
                [
                    "behaviour",
                    "rater_type",
                    "baseline_mean",
                    "day90_mean",
                    "change"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No individual 360 feedback is available.")

    # Individual KPI progress
    st.subheader("My organisational KPI progress")

    person_kpis = data["kpis"][
        data["kpis"]["participant_id"] == participant_id
    ].copy()

    if not person_kpis.empty:

        person_kpis["improvement"] = (
            person_kpis["day180"] - person_kpis["baseline"]
        )

        person_kpis.loc[
            person_kpis["better_direction"] == "lower",
            "improvement"
        ] *= -1

        st.dataframe(
            person_kpis[
                [
                    "kpi_name",
                    "unit",
                    "baseline",
                    "day180",
                    "improvement"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No individual KPI results are available.")

    st.caption(
        "Your progress is shown against your own baseline. "
        "No participant rankings or comparisons are displayed."
    )

    st.stop()

# Overview
st.header(f"{selected_sector} programme overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Programme participants", len(programme))
col2.metric("Waitlist participants", len(waitlist))
col3.metric("Programme completed", int(completed))
col4.metric("Programme dropouts", int(dropped))

st.caption(
    "Completion is based on the participant status field. "
    "It is not an attendance measure."
)


# Impact model
st.header("Impact model")

st.markdown(
    """
    **Programme goal**

    Strengthen leadership behaviours and improve relevant organisational
    outcomes.

    **Five target behaviours**
    """
)

behaviours = [
    "B1 — Sets clear priorities",
    "B2 — Delegates with accountability",
    "B3 — Gives regular feedback",
    "B4 — Raises risks early",
    "B5 — Develops team members",
]

st.columns(5)
behaviour_columns = st.columns(5)

for column, behaviour in zip(behaviour_columns, behaviours):
    column.info(behaviour)

st.markdown(
    """
    **Leading indicators:** 360-degree feedback from others and
    logged on-the-job application.

    **Lagging indicators:** Changes in the sector's selected KPIs.
    """
)



# 360-degree feedback
st.header("Leadership behaviour: 360-degree feedback")

st.caption(
    "Main comparison excludes self-ratings. Changes are Day 90 minus "
    "baseline. Positive values indicate an increase in the rating."
)

# Filter results for the selected sector
sector_360 = impact_360[
    impact_360["sector"] == selected_sector
]

sector_did = did_360[
    did_360["sector"] == selected_sector
]




def prepare_private_display(df, value_columns, count_columns):
    display = df.copy()

    mask = pd.Series(False, index=display.index)

    if "suppressed" in display.columns:
        mask = mask | display["suppressed"].fillna(True)

    for column in count_columns:
        if column in display.columns:
            counts = pd.to_numeric(
                display[column], errors="coerce"
            )
            mask = mask | counts.lt(3) | counts.isna()

    for column in value_columns + count_columns:
        if column in display.columns:
            display.loc[mask, column] = pd.NA

    display["privacy_status"] = "Visible"
    display.loc[mask, "privacy_status"] = (
        "Suppressed (small group)"
    )

    return display



st.subheader("Average behaviour change by group and rater type")

if sector_360.empty:
    st.info("No 360-degree feedback results are available.")
else:
    display_360 = prepare_private_display(
        sector_360,
        value_columns=["mean_change"],
        count_columns=["n_participants"]
    )
    display_did = prepare_private_display(
    sector_did,
    value_columns=[
        "programme",
        "waitlist",
        "difference_in_differences"
    ],
    count_columns=["n_programme", "n_waitlist"]
)

    st.dataframe(
        display_360.drop(columns=["suppressed"], errors="ignore"),
        use_container_width=True,
        hide_index=True
    )


st.subheader("Waitlist-adjusted behaviour change")

if sector_did.empty:
    st.info("No waitlist-adjusted 360 results are available.")
else:
    display_did = prepare_private_display(
    sector_did,
    value_columns=[
        "programme",
        "waitlist",
        "difference_in_differences"
    ],
    count_columns=["n_programme", "n_waitlist"]
)


    st.dataframe(
        display_did.drop(columns=["suppressed"], errors="ignore"),
        use_container_width=True,
        hide_index=True
    )

st.caption(
    "n represents participants, not individual raters. "
    "Suppressed groups are hidden to protect privacy. "
    "Waitlist-adjusted changes are descriptive comparisons, "
    "not proof of causation."
)




# Application evidence
st.header("On-the-job application")

sector_application = application_impact[
    application_impact["sector"] == selected_sector
]

if sector_application.empty:
    st.info("No application log evidence is available.")
else:
    display_application = prepare_private_display(
    sector_application,
    value_columns=[
        "application_count",
        "manager_confirmed_count"
    ],
    count_columns=[
        "participants_with_application"
    ]
)

# Suppress manager-confirmed counts below three
display_application.loc[
    display_application["manager_confirmed_count"] < 3,
    ["manager_confirmed_count"]
] = pd.NA

st.dataframe(
        display_application,
        use_container_width=True,
        hide_index=True
    )

st.caption(
    "Manager-confirmed applications are counts of confirmed log entries, "
    "not counts of unique participants."
)


# KPI results
st.header("Organisational KPI outcomes")

sector_kpis = kpi_impact[
    kpi_impact["sector"] == selected_sector
]

sector_kpi_did = kpi_did[
    kpi_did["sector"] == selected_sector
]

st.subheader("Programme and waitlist KPI changes")

if sector_kpis.empty:
    st.info("No KPI results are available.")
else:
    display_kpis = prepare_private_display(
    sector_kpis,
    value_columns=[
        "baseline_mean",
        "day180_mean",
        "mean_improvement"
    ],
    count_columns=["n"]
)

st.dataframe(
    display_kpis,
    use_container_width=True,
    hide_index=True
)

st.subheader("Waitlist-adjusted KPI changes")

if sector_kpi_did.empty:
    st.info("No waitlist-adjusted KPI results are available.")
else:
    display_kpi_did = prepare_private_display(
        sector_kpi_did,
        value_columns=[
            "programme",
            "waitlist",
            "adjusted_improvement"
        ],
        count_columns=[
            "n_programme",
            "n_waitlist"
        ]
    )

    st.dataframe(
        display_kpi_did,
        use_container_width=True,
        hide_index=True
    )

st.caption(
    "KPI improvements account for whether higher or lower values are better. "
    "Missing Day-180 values are excluded from paired comparisons."
)


# Evidence ladder
st.header("Evidence ladder")

sector_evidence = evidence[
    evidence["sector"] == selected_sector
]

if sector_evidence.empty:
    st.info("No evidence ladder results are available.")
else:
    st.dataframe(
        sector_evidence,
        use_container_width=True,
        hide_index=True
    )

st.caption(
    "The highest level indicates the highest level of evidence available "
    "in the data. It does not mean that positive impact was demonstrated. "
    "Relevance scores represent participant reaction, not attendance."
)


# ROI
st.header("Illustrative financial assessment")

sector_roi = roi[roi["sector"] == selected_sector]

if sector_roi.empty:
    st.info("No ROI assessment is available.")
else:
    result = sector_roi.iloc[0]

    st.subheader(str(result["status"]))

    if result["status"] == "Illustrative range":
        roi_col1, roi_col2 = st.columns(2)

        roi_col1.metric(
            "Waitlist-adjusted scenario",
            f"{result['roi_low_pct']:.1f}%"
        )

        roi_col2.metric(
            "Participant-estimate scenario",
            f"{result['roi_high_pct']:.1f}%"
        )

        st.write(
            f"Estimated benefit range: "
            f"${result['low_benefit_usd']:,.0f} – "
            f"${result['high_benefit_usd']:,.0f}"
        )

        st.write(f"Programme cost: ${result['cost_usd']:,.0f}")

    else:
        st.warning(
            f"ROI not shown. {result['reason']}"
        )

    st.caption(
        "These are illustrative scenarios based on supplied monetary "
        "assumptions and participant estimates. They are not audited "
        "financial returns or proof of programme causation."
    )

if selected_sector == "Defence":
    st.info(
        "Intangible benefit: DF_K2 — national staff share. "
        "No monetary value was supplied, so it is excluded from ROI."
    )



# Data quality
if selected_role == "Programme lead":
    st.header("Data quality and handling")

    if issues.empty:
        st.success("No data quality issues were identified.")
    else:
        st.write(f"**{len(issues)} data quality issues identified.**")

        sector_issue_text = (
            "The validation log covers all sectors and source files, "
            "not just the selected sector."
        )
        st.caption(sector_issue_text)

        st.dataframe(
            issues,
            use_container_width=True,
            hide_index=True
        )


# AI Sponsor Summary
if selected_role == "Programme lead":
   st.header("AI-drafted sponsor summary")

st.caption(
    "AI-generated commentary is subject to automated validation "
    "and human review. It is not an approved assessment by default."
)

if st.button("Generate sponsor summary", key="generate_sponsor"):
    with st.spinner("Generating local AI commentary..."):
        result = generate_sponsor_summary(selected_sector)

    st.session_state["sponsor_result"] = result

    # Clear the previous decision when a new draft is generated
    st.session_state.pop("sponsor_decision", None)


if "sponsor_result" in st.session_state:

    result = st.session_state["sponsor_result"]
    ai_result = result["ai_result"]

    st.subheader("Verified assessment")
    st.text(result["verified_narrative"])

    if ai_result["success"]:

        st.subheader("AI-generated commentary")
        st.warning("Pending human review")

        st.write(ai_result["text"])

        audit_timestamp = ai_result.get("audit_timestamp")

        if not audit_timestamp:
            st.error(
                "Audit record timestamp is missing. "
                "Human approval is unavailable."
            )

        else:
            # Retrieve the current decision from the audit log
            audit_path = Path("data/ai_audit_log.csv")

            with audit_path.open(
                "r",
                newline="",
                encoding="utf-8"
            ) as file:

                audit_rows = list(csv.DictReader(file))

            matching_rows = [
                row for row in audit_rows
                if row["timestamp"] == audit_timestamp
            ]

            if not matching_rows:
                st.error("Draft not found in the audit log.")

            else:
                audit_record = matching_rows[0]
                current_status = audit_record["approval_status"]

                if current_status == "Pending human review":

                    approver = st.text_input(
                        "Reviewer name",
                        key="sponsor_approver"
                    )

                    col_approve, col_reject = st.columns(2)

                    with col_approve:
                        if st.button(
                            "Approve draft",
                            key="approve_sponsor"
                        ):

                            if not approver.strip():
                                st.error(
                                    "Enter the reviewer name first."
                                )

                            else:
                                try:
                                    record_human_decision(
                                        audit_timestamp,
                                        "Approved",
                                        approver
                                    )

                                    st.success(
                                        "Draft approved and saved."
                                    )
                                    st.rerun()

                                except ValueError as error:
                                    st.error(str(error))

                    with col_reject:
                        if st.button(
                            "Reject draft",
                            key="reject_sponsor"
                        ):

                            if not approver.strip():
                                st.error(
                                    "Enter the reviewer name first."
                                )

                            else:
                                try:
                                    record_human_decision(
                                        audit_timestamp,
                                        "Rejected",
                                        approver
                                    )

                                    st.success(
                                        "Draft rejected and saved."
                                    )
                                    st.rerun()

                                except ValueError as error:
                                    st.error(str(error))

                else:
                    # Display the persisted decision
                    if current_status == "Approved":
                        st.success("Human-approved AI commentary")
                    elif current_status == "Rejected":
                        st.error("AI commentary rejected by reviewer")
                    else:
                        st.warning(current_status)

                    st.write(
                        f"Reviewer: {audit_record['approver']}"
                    )

                    st.write(
                        f"Decision timestamp: "
                        f"{audit_record['approval_timestamp']}"
                    )

    else:
        st.error("AI draft rejected or generation failed.")

        st.write(
            ai_result.get(
                "error",
                "No further details available."
            )
        )

st.divider()
st.caption(
    "Internal assessment tool | Synthetic work-sample data | "
    "Use evidence with appropriate caution."
)
