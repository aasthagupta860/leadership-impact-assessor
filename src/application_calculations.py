import pandas as pd


def calculate_application_impact(data):
    applications = data["application_log"].copy()

    participants = data["participants"][
        ["participant_id", "sector", "group"]
    ].drop_duplicates(subset="participant_id")

    applications = applications.merge(
        participants,
        on="participant_id",
        how="left",
        indicator=True
    )

    # Keep only application records linked to valid participants
    applications = applications[
        applications["_merge"] == "both"
    ].drop(columns="_merge")

    # Count logged applications and manager-confirmed applications
    summary = (
        applications
        .groupby(["sector", "group", "behaviour"])
        .agg(
            application_count=("log_id", "count"),
            participants_with_application=("participant_id", "nunique"),
            manager_confirmed_count=("manager_confirmed", 
                                     lambda x: (x.astype(str).str.strip().str.upper() == "Y").sum())
        )
        .reset_index()
    )

    return summary