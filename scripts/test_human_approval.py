
import csv
from pathlib import Path
from datetime import datetime, timezone

from src.ai_summary import record_human_decision

LOG_PATH = Path("data/ai_audit_log.csv")

# Preserve the original audit log during testing
original_content = LOG_PATH.read_text(encoding="utf-8")

test_timestamp = datetime.now(timezone.utc).isoformat()

try:
    # Add a temporary, valid pending draft
    test_row = {
        "timestamp": test_timestamp,
        "sector": "TEST",
        "model": "test-model",
        "draft_text": "Test commentary without numerical claims.",
        "validation_status": "Passed",
        "approval_status": "Pending human review",
        "approver": "",
        "approval_timestamp": "",
        "rejection_reason": "",
    }

    with LOG_PATH.open("a+", newline="", encoding="utf-8") as file:
        file.seek(0, 2)  # Move to the end of the file
        is_empty = file.tell() == 0

        writer = csv.DictWriter(file, fieldnames=test_row.keys())

        if is_empty:
          writer.writeheader()

        writer.writerow(test_row)

    # Test successful approval
    record_human_decision(
        test_timestamp,
        "Approved",
        "Test Reviewer"
    )

    with LOG_PATH.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    approved_row = next(
        row for row in rows
        if row["timestamp"] == test_timestamp
    )

    assert approved_row["approval_status"] == "Approved"
    assert approved_row["approver"] == "Test Reviewer"
    assert approved_row["approval_timestamp"] != ""

    print("PASS: Valid draft approved and logged.")

    # Test that the same draft cannot be approved twice
    try:
        record_human_decision(
            test_timestamp,
            "Approved",
            "Another Reviewer"
        )
        raise AssertionError("Duplicate approval was allowed.")
    except ValueError:
        print("PASS: Duplicate decision rejected.")
    # Test that a draft rejected by validation cannot be approved
    invalid_timestamp = datetime.now(timezone.utc).isoformat()

    invalid_row = {
        "timestamp": invalid_timestamp,
        "sector": "TEST",
        "model": "test-model",
        "draft_text": "Unsupported numerical claim.",
        "validation_status": "Rejected",
        "approval_status": "Rejected by validation",
        "approver": "",
        "approval_timestamp": "",
        "rejection_reason": "Contains unsupported claims",
    }

    with LOG_PATH.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=invalid_row.keys())
        writer.writerow(invalid_row)

    try:
        record_human_decision(
            invalid_timestamp,
            "Approved",
            "Test Reviewer"
        )
        raise AssertionError("Invalid draft was approved.")
    except ValueError:
        print("PASS: Draft rejected by validation cannot be approved.")
finally:
    # Restore the original audit log
    LOG_PATH.write_text(original_content, encoding="utf-8")

print("Original audit log restored.")
