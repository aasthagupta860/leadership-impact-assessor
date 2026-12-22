
import pandas as pd


def validate_data(data):
    """
    Identify data quality issues across all seven datasets.
    Original CSV files are never modified.
    """

    issues = []

    def add_issue(file, row, record_id, issue, action, impact):
        issues.append({
            "file": file,
            "row": row,
            "record_id": record_id,
            "issue": issue,
            "handling": action,
            "impact": impact
        })

    participants = data["participants"]
    ratings = data["ratings_360"]
    kpis = data["kpis"]
    estimates = data["participant_estimates"]
    costs = data["costs"]
    assumptions = data["kpi_value_assumptions"]
    application = data["application_log"]

    # 1. Duplicate participant IDs
    duplicates = participants[
        participants.duplicated("participant_id", keep="first")
    ]

    for idx, row in duplicates.iterrows():
        add_issue(
            "participants.csv",
            idx + 2,
            row["participant_id"],
            "Duplicate participant record",
            "Exclude the repeated record from cohort counts; retain original CSV.",
            "Prevents double counting."
        )

    # 2. Missing Level 1 relevance scores
    missing_l1 = participants[
        participants["l1_relevance_score"].isna()
    ]

    for idx, row in missing_l1.iterrows():
        if row["group"] != "waitlist":
            add_issue(
                "participants.csv",
                idx + 2,
                row["participant_id"],
                "Missing Level 1 relevance score",
                "Flag for review; do not impute.",
                "May affect relevance analysis."
            )

    # 3. Invalid 360 ratings
    invalid_scores = ratings[
        (
            ratings["baseline_mean"].notna()
            & ~ratings["baseline_mean"].between(1, 5)
        )
        |
        (
            ratings["day90_mean"].notna()
            & ~ratings["day90_mean"].between(1, 5)
        )
    ]

    for idx, row in invalid_scores.iterrows():
        add_issue(
            "ratings_360.csv",
            idx + 2,
            row["participant_id"],
            "360 rating outside 1–5 scale",
            "Exclude invalid rating from calculation; retain raw value.",
            "Affected observation cannot contribute to valid score."
        )

    # 4. Invalid rater counts
    invalid_raters = ratings[ratings["n_raters"] <= 0]

    for idx, row in invalid_raters.iterrows():
        add_issue(
            "ratings_360.csv",
            idx + 2,
            row["participant_id"],
            "Zero or negative rater count",
            "Exclude affected rating from calculation.",
            "No valid rater evidence for this observation."
        )

    # 5. Missing Day-90 ratings
    missing_day90 = ratings[ratings["day90_mean"].isna()]

    for idx, row in missing_day90.iterrows():
        add_issue(
            "ratings_360.csv",
            idx + 2,
            row["participant_id"],
            "Missing Day-90 rating",
            "Exclude from paired baseline-to-Day-90 comparison.",
            "Reduces available paired observations."
        )

    # 6. Missing Day-180 KPIs
    missing_kpis = kpis[kpis["day180"].isna()]

    for idx, row in missing_kpis.iterrows():
        add_issue(
            "kpis.csv",
            idx + 2,
            row["participant_id"],
            f"Missing Day-180 KPI: {row['kpi_code']}",
            "Exclude from paired KPI change calculation.",
            "Reduces available KPI evidence."
        )

    # 7. Invalid confidence percentages
    invalid_confidence = estimates[
        ~estimates["confidence_pct"].between(0, 100)
    ]

    for idx, row in invalid_confidence.iterrows():
        add_issue(
            "participant_estimates.csv",
            idx + 2,
            row["participant_id"],
            "Confidence outside 0–100%",
            "Exclude invalid estimate from ROI calculation.",
            "Prevents unsupported high-end ROI."
        )
    
    # 8. Programme estimates must belong to programme participants
    participant_groups = (
        participants.drop_duplicates("participant_id")
        .set_index("participant_id")["group"]
    )

    for idx, row in estimates.iterrows():
        participant_group = participant_groups.get(
            row["participant_id"]
        )

        if participant_group == "waitlist":
            add_issue(
                "participant_estimates.csv",
                idx + 2,
                row["participant_id"],
                "Waitlist participant has programme attribution estimate",
                "Exclude from ROI calculation; retain original record.",
                "Prevents waitlist estimates from inflating programme ROI."
            )

    # 8. Application log references unknown participants
    orphan_logs = application[
        ~application["participant_id"].isin(
            participants["participant_id"]
        )
    ]

    for idx, row in orphan_logs.iterrows():
        add_issue(
            "application_log.csv",
            idx + 2,
            row["participant_id"],
            "Participant ID not found in participants.csv",
            "Exclude from participant-linked analysis.",
            "Cannot attribute application evidence."
        )

    # 9. Mixed currencies in sector costs
    currency_counts = costs.groupby("sector")["currency"].nunique()

    for sector in currency_counts[currency_counts > 1].index:
        add_issue(
            "costs.csv",
            "Multiple rows",
            sector,
            "Multiple currencies within sector costs",
            "Do not combine amounts until a documented FX rate is available.",
            "ROI for this sector cannot use an unsupported total cost."
        )

    # 10. Missing monetary assumptions
    missing_assumptions = assumptions[
        assumptions["usd_value_per_unit_change"].isna()
    ]

    for idx, row in missing_assumptions.iterrows():
        add_issue(
            "kpi_value_assumptions.csv",
            idx + 2,
            row["kpi_code"],
            "KPI has no monetary value assumption",
            "Keep as an intangible benefit; do not monetise.",
            "Exclude from financial ROI."
        )

    # 11. Dropped participants
    dropped = participants[
        participants["status"].str.lower() == "dropped"
    ]

    for idx, row in dropped.iterrows():
        add_issue(
            "participants.csv",
            idx + 2,
            row["participant_id"],
            "Participant dropped out",
            "Retain in cohort accounting; exclude unavailable follow-up data.",
            "Report dropout count and denominator transparently."
        )
    
    return pd.DataFrame(issues)
