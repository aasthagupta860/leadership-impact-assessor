import csv
from datetime import datetime, timezone
from pathlib import Path
from src.ai_client import generate_ai_response
from src.data_loader import load_data
from src.impact_calculations import (
    calculate_difference_in_differences,
    calculate_kpi_difference_in_differences,
)
from src.application_calculations import calculate_application_impact
from src.evidence_ladder import calculate_evidence_ladder
from src.roi_calculations import calculate_roi


def prepare_sponsor_facts(sector):
    data = load_data()

    did_360 = calculate_difference_in_differences(data)
    kpi_did = calculate_kpi_difference_in_differences(data)
    application = calculate_application_impact(data)
    evidence = calculate_evidence_ladder(data)
    roi = calculate_roi(data)

    participants = data["participants"].drop_duplicates(
        "participant_id"
    )
    sector_people = participants[participants["sector"] == sector]

    programme = sector_people[sector_people["group"] == "programme"]
    waitlist = sector_people[sector_people["group"] == "waitlist"]

    sector_360 = did_360[
        (did_360["sector"] == sector)
        & (did_360["rater_type"] == "manager")
        & (~did_360["suppressed"])
    ]

    sector_kpi = kpi_did[
        (kpi_did["sector"] == sector)
        & (~kpi_did["suppressed"])
    ]

    sector_application = application[
        (application["sector"] == sector)
        & (application["group"] == "programme")
    ]

    sector_evidence = evidence[evidence["sector"] == sector]

    sector_roi = roi[roi["sector"] == sector]

    roi_row = sector_roi.iloc[0].to_dict() if not sector_roi.empty else {}

    return {
        "sector": sector,
        "programme_participants": len(programme),
        "waitlist_participants": len(waitlist),
        "programme_completed": int(programme["status"].eq("completed").sum()),
        "programme_dropouts": int(programme["status"].eq("dropped").sum()),
        "360_difference_in_differences": sector_360.to_dict("records"),
        "kpi_difference_in_differences": sector_kpi.to_dict("records"),
        "application_evidence": sector_application.to_dict("records"),
        "evidence_ladder": sector_evidence.to_dict("records"),
        "roi": roi_row,
    }


def build_verified_narrative(facts):
    lines = []

    lines.append(
        f"The {facts['sector']} programme included "
        f"{facts['programme_participants']} participants. "
        f"{facts['programme_completed']} completed and "
        f"{facts['programme_dropouts']} dropped out."
    )

    lines.append(
        "The following 360 results are manager-rated, "
        "waitlist-adjusted differences in rating points:"
    )

    for row in facts["360_difference_in_differences"]:
        lines.append(
            f"{row['behaviour']}: {row['difference_in_differences']:.3f} "
            f"rating points; programme n={int(row['n_programme'])}, "
            f"waitlist n={int(row['n_waitlist'])}."
        )

    lines.append("KPI results (positive values indicate improvement):")

    for row in facts["kpi_difference_in_differences"]:
        unit = row["unit"]

        if unit == "%":
            unit = "percentage points"

        lines.append(
            f"{row['kpi_name']}: programme improvement "
            f"{row['programme']:.3f} {unit}; waitlist improvement "
            f"{row['waitlist']:.3f} {unit}; adjusted improvement "
            f"{row['adjusted_improvement']:.3f} {unit}."
        )

    lines.append(
        "Application log counts are entries, not unique participants:"
    )

    for row in facts["application_evidence"]:
        lines.append(
            f"{row['behaviour']}: {int(row['application_count'])} entries, "
            f"{int(row['participants_with_application'])} unique participants, "
            f"{int(row['manager_confirmed_count'])} manager-confirmed entries."
        )

    roi = facts["roi"]

    if roi.get("status") == "Illustrative range":
        lines.append(
            f"Illustrative ROI range: {roi['roi_low_pct']:.2f}% "
            f"to {roi['roi_high_pct']:.2f}%. "
            "This is not an audited financial return."
        )
    else:
        lines.append(
            f"ROI not shown: {roi.get('reason', 'Insufficient evidence or data')}."
        )

    lines.append(
        "These comparisons describe observed differences and do not establish "
        "that the programme caused the changes."
    )

    return "\n".join(lines)

import re



def validate_ai_commentary(text):
    """
    Reject AI commentary containing numerical claims,
    unsupported impact language, or invented statistics.

    Report every detected restriction rather than stopping
    at the first one.
    """

    if not text or not text.strip():
        return {
            "valid": False,
            "reason": "AI returned an empty commentary.",
            "issues": ["Empty commentary"]
        }

    prohibited_patterns = {
        "Numerical claims": r"\d",
        "Significance claims": r"\bsignificant(?:ly)?\b",
        "Causation claims": r"\bcaused?\b",
        "Proof claims": r"\bproven\b",
        "Impact claims": r"\bimpact(?:ed|ing)?\b",
        "ROI claims": r"\breturn on investment\b|\bROI\b",
        "Universal participant claims": r"\ball participants\b",
        "Consistency claims": r"\bconsistently\b",
    }

    detected_issues = []

    for issue_name, pattern in prohibited_patterns.items():
        if re.search(pattern, text, flags=re.IGNORECASE):
            detected_issues.append(issue_name)

    if detected_issues:
        return {
            "valid": False,
            "reason": (
                "Commentary contains restricted claims: "
                + ", ".join(detected_issues)
            ),
            "issues": detected_issues
        }

    return {
        "valid": True,
        "reason": "No restricted claims detected.",
        "issues": []
    }



def log_ai_draft(sector, ai_result):
    """Save every AI generation attempt to the audit CSV."""

    log_path = Path("data/ai_audit_log.csv")

    validation = ai_result.get("validation", {})

    if ai_result.get("success"):
        validation_status = "Passed"
        approval_status = "Pending human review"
        rejection_reason = ""
    elif validation:
        validation_status = "Rejected"
        approval_status = "Rejected by validation"
        rejection_reason = validation.get("reason", "")
    else:
        validation_status = "Not generated"
        approval_status = "Generation failed"
        rejection_reason = ai_result.get("error", "Unknown error")
    timestamp = datetime.now(timezone.utc).isoformat()
    row = {
        "timestamp": timestamp,
        "sector": sector,
        "model": ai_result.get("model", "Unknown"),
        "draft_text": ai_result.get("text", ""),
        "validation_status": validation_status,
        "approval_status": approval_status,
        "approver": "",
        "approval_timestamp": "",
        "rejection_reason": rejection_reason,
    }

    with log_path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=row.keys())

        if file.tell() == 0:
            writer.writeheader()

        writer.writerow(row)
        return timestamp


def generate_sponsor_summary(sector):
    facts = prepare_sponsor_facts(sector)
    verified_narrative = build_verified_narrative(facts)

    prompt = f"""
You are writing a short qualitative commentary for a leadership programme sponsor.

Use the verified assessment below only to understand the evidence.

VERIFIED ASSESSMENT:
{verified_narrative}

Write a commentary of no more than 120 words.

Strict rules:
- Do not include any numbers, percentages, dates, or financial figures.
- Do not repeat KPI values or 360 rating values.
- Do not claim statistical significance or causation.
- Do not claim that evidence availability proves programme impact.
- Do not invent facts, participant experiences, or recommendations.
- Discuss only broad patterns, limitations, and evidence quality.
- If the evidence does not support a conclusion, say so.
- Use neutral, professional language.
"""

    ai_result = generate_ai_response(prompt)

    if ai_result["success"]:
        validation = validate_ai_commentary(ai_result["text"])
        ai_result["validation"] = validation

        if not validation["valid"]:
            ai_result["success"] = False
            ai_result["error"] = (
                "AI commentary rejected: " + validation["reason"]
            )
    else:
        ai_result["validation"] = {
            "valid": False,
            "reason": "AI generation failed."
        }

    audit_timestamp = log_ai_draft(sector, ai_result)
    ai_result["audit_timestamp"] = audit_timestamp

    return {
        "facts": facts,
        "verified_narrative": verified_narrative,
        "ai_result": ai_result,
    }

def record_human_decision(timestamp, decision, approver):
    """Persist a human approval or rejection in the audit CSV."""

    if decision not in ("Approved", "Rejected"):
        raise ValueError("Invalid approval decision.")

    if not approver or not approver.strip():
        raise ValueError("Reviewer name is required.")

    log_path = Path("data/ai_audit_log.csv")

    if not log_path.exists():
        raise FileNotFoundError("AI audit log does not exist.")

    with log_path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        fieldnames = reader.fieldnames

    found = False

    for row in rows:
        if row["timestamp"] == timestamp:

            if row["validation_status"] != "Passed":
                raise ValueError(
                    "A draft that failed validation cannot be approved."
                )

            if row["approval_status"] != "Pending human review":
                raise ValueError("This draft already has a decision.")

            row["approval_status"] = decision
            row["approver"] = approver.strip()
            row["approval_timestamp"] = datetime.now(
                timezone.utc
            ).isoformat()

            found = True
            break

    if not found:
        raise ValueError("Draft not found in the audit log.")

    with log_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return True
