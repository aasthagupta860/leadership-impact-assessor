
import pandas as pd

from src.impact_calculations import calculate_kpi_difference_in_differences


def calculate_roi(data):
    participants = data["participants"].drop_duplicates(
        subset="participant_id"
    )

    estimates = data["participant_estimates"].copy()
    assumptions = data["kpi_value_assumptions"].copy()
    costs = data["costs"].copy()

    programme = participants[
        participants["group"] == "programme"
    ][["participant_id", "sector"]]

    # Only use estimates from programme participants.
    estimates = estimates.merge(
        programme,
        on="participant_id",
        how="inner"
    )

    # Exclude invalid confidence values.
    estimates = estimates[
        estimates["confidence_pct"].between(0, 100)
    ].copy()

    # Attach baseline KPI values and monetary assumptions.
    kpis = data["kpis"][
        ["participant_id", "kpi_code", "baseline"]
    ].copy()

    estimates = estimates.merge(
        kpis,
        on=["participant_id", "kpi_code"],
        how="left"
    )

    estimates = estimates.merge(
        assumptions[
            ["kpi_code", "usd_value_per_unit_change"]
        ],
        on="kpi_code",
        how="left"
    )

    # Participant-estimate scenario.
    estimates["estimated_units"] = (
        estimates["baseline"]
        * estimates["pct_change_attributed_to_programme"]
        / 100
    )

    estimates["high_benefit_usd"] = (
        estimates["estimated_units"]
        * estimates["confidence_pct"]
        / 100
        * estimates["usd_value_per_unit_change"]
    )

    # Waitlist-adjusted KPI scenario.
    kpi_impact = calculate_kpi_difference_in_differences(data)

    kpi_impact = kpi_impact.merge(
        assumptions[
            ["kpi_code", "usd_value_per_unit_change"]
        ],
        on="kpi_code",
        how="left"
    )

    # Use the actual paired programme sample for each KPI.
    kpi_impact["low_benefit_usd"] = (
        kpi_impact["adjusted_improvement"]
        * kpi_impact["usd_value_per_unit_change"]
        * kpi_impact["n_programme"]
    )

    results = []

    for sector in ["BFSI", "Energy", "Defence"]:

        sector_costs = costs[costs["sector"] == sector]
        currencies = sector_costs["currency"].dropna().unique()

        cost_usd = None
        reason = ""

        if len(currencies) == 1 and currencies[0] == "USD":
            cost_usd = sector_costs["amount"].sum()
        else:
            reason = "Mixed currencies; no FX assumption supplied."

        # Only monetised KPIs for this sector.
        monetised_codes = assumptions[
            (assumptions["sector"] == sector)
            & assumptions["usd_value_per_unit_change"].notna()
        ]["kpi_code"].tolist()

        sector_kpis = kpi_impact[
            (kpi_impact["sector"] == sector)
            & (kpi_impact["kpi_code"].isin(monetised_codes))
        ].copy()

        # Require at least 8 paired participants in both groups
        # for every monetised KPI.
        sufficient_kpi_evidence = (
            len(sector_kpis) == len(monetised_codes)
            and not sector_kpis.empty
            and (sector_kpis["n_programme"] >= 8).all()
            and (sector_kpis["n_waitlist"] >= 8).all()
            and sector_kpis["adjusted_improvement"].notna().all()
        )

        # Require at least 8 valid participant estimates
        # for every monetised KPI in the high scenario.
        sector_estimates = estimates[
            (estimates["sector"] == sector)
            & (estimates["kpi_code"].isin(monetised_codes))
        ].dropna(subset=["high_benefit_usd"])

        estimate_counts = (
            sector_estimates.groupby("kpi_code")["participant_id"]
            .nunique()
        )

        sufficient_estimate_evidence = all(
            estimate_counts.get(code, 0) >= 8
            for code in monetised_codes
        )

        low_benefit = (
            sector_kpis["low_benefit_usd"].sum()
            if sufficient_kpi_evidence else None
        )

        high_benefit = (
            sector_estimates["high_benefit_usd"].sum()
            if sufficient_estimate_evidence else None
        )

        roi_low = None
        roi_high = None
        status = "ROI not shown"

        if sector == "Energy":
            reason = "Mixed USD and AED costs; no FX assumption supplied."

        elif cost_usd is None or cost_usd <= 0:
            reason = "Valid USD programme cost is unavailable."

        elif not sufficient_kpi_evidence:
            reason = "Insufficient paired KPI evidence for the monetised KPIs."

        elif not sufficient_estimate_evidence:
            reason = "Insufficient valid participant estimates."

        elif low_benefit <= 0 or high_benefit <= 0:
            reason = "No positive monetised benefit estimate."

        elif high_benefit < low_benefit:
            reason = (
                "Participant-estimate scenario is below the "
                "waitlist-adjusted scenario; no range is presented."
            )

        else:
            status = "Illustrative range"
            roi_low = (low_benefit - cost_usd) / cost_usd * 100
            roi_high = (high_benefit - cost_usd) / cost_usd * 100

        results.append({
            "sector": sector,
            "status": status,
            "low_benefit_usd": low_benefit,
            "high_benefit_usd": high_benefit,
            "cost_usd": cost_usd,
            "roi_low_pct": roi_low,
            "roi_high_pct": roi_high,
            "reason": reason
        })

    return pd.DataFrame(results)
