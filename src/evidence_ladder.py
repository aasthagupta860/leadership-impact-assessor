
import pandas as pd


def calculate_evidence_ladder(data):
    participants = data["participants"].drop_duplicates(
        subset="participant_id"
    ).copy()

    ratings = data["ratings_360"].copy()
    applications = data["application_log"].copy()
    kpis = data["kpis"].copy()

    results = []

    for (sector, group), cohort in participants.groupby(
        ["sector", "group"]
    ):
        participant_ids = set(cohort["participant_id"])

        completed = (cohort["status"] == "completed").sum()

        relevance = cohort["l1_relevance_score"].dropna()
        relevance_mean = (
            round(relevance.mean(), 2)
            if not relevance.empty else None
        )

        external_ratings = ratings[
            (ratings["participant_id"].isin(participant_ids))
            & (ratings["rater_type"] != "self")
            & ratings["day90_mean"].between(1, 5)
            & ratings["baseline_mean"].between(1, 5)
            & (ratings["n_raters"] > 0)
        ]

        behaviour_participants = external_ratings[
            "participant_id"
        ].nunique()

        cohort_applications = applications[
            applications["participant_id"].isin(participant_ids)
        ]

        confirmed_applications = (
            cohort_applications["manager_confirmed"]
            .astype(str).str.strip().str.upper() == "Y"
        ).sum()

        cohort_kpis = kpis[
            kpis["participant_id"].isin(participant_ids)
        ]

        paired_kpis = cohort_kpis.dropna(
            subset=["baseline", "day180"]
        )

        kpi_participants = paired_kpis[
            "participant_id"
        ].nunique()

        highest_level = 1

        if behaviour_participants > 0 or confirmed_applications > 0:
            highest_level = 2

        if kpi_participants > 0:
            highest_level = 3

        # Suppress small cohorts
        suppressed = len(cohort) < 3

        results.append({
            "sector": sector,
            "group": group,
            "cohort_size": None if suppressed else len(cohort),
            "completed": None if suppressed else completed,
            "mean_relevance": None if suppressed else relevance_mean,
            "participants_with_360_evidence": (
                None if suppressed else behaviour_participants
            ),
            "manager_confirmed_applications": (
                None if suppressed else confirmed_applications
            ),
            "participants_with_paired_kpi": (
                None if suppressed else kpi_participants
            ),
            "highest_evidence_level": (
                None if suppressed else highest_level
            ),
            "privacy_status": (
                "Suppressed" if suppressed else "Visible"
            )
        })

    return pd.DataFrame(results)
