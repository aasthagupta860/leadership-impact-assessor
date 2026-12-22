
import pandas as pd
import numpy as np


def calculate_360_impact(data):
    """
    Calculate baseline-to-Day-90 change by sector,
    behaviour and rater type.

    Self-ratings are excluded from the main analysis.
    """

    ratings = data["ratings_360"].copy()
    participants = data["participants"].drop_duplicates(
        "participant_id"
    )

    ratings = ratings.merge(
        participants[["participant_id", "sector", "group"]],
        on="participant_id",
        how="inner",
        validate="many_to_one"
    )

    # Exclude self-ratings and invalid observations
    ratings = ratings[ratings["rater_type"] != "self"]

    valid = (
        ratings["baseline_mean"].between(1, 5)
        & ratings["day90_mean"].between(1, 5)
        & (ratings["n_raters"] > 0)
    )

    ratings = ratings[valid].copy()

    ratings["change"] = (
        ratings["day90_mean"] - ratings["baseline_mean"]
    )

    # Aggregate at participant level first
    participant_changes = (
        ratings.groupby(
            ["sector", "group", "behaviour",
             "rater_type", "participant_id"],
            as_index=False
        )
        .agg(change=("change", "mean"))
    )

    # Aggregate participant changes, not individual rater counts
    summary = (
        participant_changes.groupby(
            ["sector", "group", "behaviour", "rater_type"],
            as_index=False
        )
        .agg(
            mean_change=("change", "mean"),
            n_participants=("participant_id", "nunique")
        )
    )

    summary["suppressed"] = summary["n_participants"] < 3

    return summary


def calculate_difference_in_differences(data):
    """
    Programme change minus waitlist change.
    Calculated separately for each sector, behaviour
    and rater type.
    """

    summary = calculate_360_impact(data)

    pivot = summary.pivot_table(
        index=["sector", "behaviour", "rater_type"],
        columns="group",
        values="mean_change"
    ).reset_index()

    counts = summary.pivot_table(
        index=["sector", "behaviour", "rater_type"],
        columns="group",
        values="n_participants"
    ).reset_index()

    counts = counts.rename(columns={
        "programme": "n_programme",
        "waitlist": "n_waitlist"
    })

    result = pivot.merge(
        counts,
        on=["sector", "behaviour", "rater_type"],
        how="left"
    )

    if "programme" not in result.columns:
        result["programme"] = np.nan

    if "waitlist" not in result.columns:
        result["waitlist"] = np.nan

    result["difference_in_differences"] = (
        result["programme"] - result["waitlist"]
    )

    result["suppressed"] = (
        (result["n_programme"] < 3)
        | (result["n_waitlist"] < 3)
        | result["programme"].isna()
        | result["waitlist"].isna()
    )

    return result


def calculate_kpi_impact(data):
    """
    Compare baseline and Day-180 KPI changes
    between programme and waitlist groups.
    """

    kpis = data["kpis"].copy()
    participants = data["participants"].drop_duplicates(
        "participant_id"
    )

    kpis = kpis.merge(
        participants[["participant_id", "sector", "group"]],
        on="participant_id",
        how="inner",
        validate="many_to_one"
    )

    kpis = kpis.dropna(
        subset=["baseline", "day180"]
    )

    kpis["raw_change"] = kpis["day180"] - kpis["baseline"]

    # Positive means improvement, regardless of KPI direction
    kpis["improvement"] = np.where(
        kpis["better_direction"] == "higher",
        kpis["raw_change"],
        -kpis["raw_change"]
    )

    summary = (
        kpis.groupby(
            ["sector", "kpi_code", "kpi_name",
             "unit", "better_direction", "group"],
            as_index=False
        )
        .agg(
            baseline_mean=("baseline", "mean"),
            day180_mean=("day180", "mean"),
            mean_improvement=("improvement", "mean"),
            n=("participant_id", "nunique")
        )
    )

    return summary


def calculate_kpi_difference_in_differences(data):
    """
    Calculate the waitlist-adjusted KPI improvement.
    Positive values indicate improvement.
    """

    summary = calculate_kpi_impact(data)

    pivot = summary.pivot_table(
        index=[
            "sector", "kpi_code", "kpi_name",
            "unit", "better_direction"
        ],
        columns="group",
        values="mean_improvement"
    ).reset_index()

    counts = summary.pivot_table(
        index=["sector", "kpi_code"],
        columns="group",
        values="n"
    ).reset_index()

    counts = counts.rename(columns={
        "programme": "n_programme",
        "waitlist": "n_waitlist"
    })

    result = pivot.merge(
        counts,
        on=["sector", "kpi_code"],
        how="left"
    )

    if "programme" not in result.columns:
        result["programme"] = np.nan

    if "waitlist" not in result.columns:
        result["waitlist"] = np.nan

    result["adjusted_improvement"] = (
        result["programme"] - result["waitlist"]
    )

    result["suppressed"] = (
        (result["n_programme"] < 3)
        | (result["n_waitlist"] < 3)
        | result["programme"].isna()
        | result["waitlist"].isna()
    )

    return result
