
from src.ai_summary import validate_ai_commentary

test_cases = [
    {
        "text": "The programme showed improvements in leadership behaviours.",
        "expected": True,
    },
    {
        "text": "The programme achieved 38.69% ROI.",
        "expected": False,
    },
    {
        "text": "The programme caused significant improvements.",
        "expected": False,
    },
    {
        "text": "All participants consistently applied the learning.",
        "expected": False,
    },
    {
        "text": "The programme showed positive changes across teams.",
        "expected": True,
    },
    {
        "text": "B1 showed an improvement in leadership ratings.",
        "expected": False,
    },
    {
        "text": (
            "The programme caused significant improvements "
            "with 40% ROI across all participants."
        ),
        "expected": False,
        "expected_issues": [
            "Numerical claims",
            "Significance claims",
            "Causation claims",
            "ROI claims",
            "Universal participant claims",
        ],
    },
]

for test in test_cases:
    result = validate_ai_commentary(test["text"])

    passed = result["valid"] == test["expected"]

    if "expected_issues" in test:
        passed = (
            passed
            and result["issues"] == test["expected_issues"]
        )

    print(f"Test: {test['text']}")
    print(f"Expected: {test['expected']} | Actual: {result['valid']}")

    if "expected_issues" in test:
        print("Detected issues:", result["issues"])

    print("PASS" if passed else "FAIL")
    print("-" * 50)
