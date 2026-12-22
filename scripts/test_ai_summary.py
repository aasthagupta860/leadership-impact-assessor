
from src.ai_summary import (
    generate_sponsor_summary,
    build_verified_narrative,
)

sector = "BFSI"

result = generate_sponsor_summary(sector)

print("\n--- VERIFIED INPUT FACTS ---")
print(result["facts"])

print("\n--- DETERMINISTIC VERIFIED NARRATIVE ---")
print(build_verified_narrative(result["facts"]))

print("\n--- AI SPONSOR SUMMARY ---")

if result["ai_result"]["success"]:
    print(result["ai_result"]["text"])
else:
    print("AI generation failed:")
    print(result["ai_result"]["error"])
