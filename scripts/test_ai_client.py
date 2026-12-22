
from src.ai_client import generate_ai_response


prompt = """
Write a short summary of a leadership programme assessment.

Available facts:
- Programme participants: 12
- Completed participants: 11
- Dropouts: 1

Do not introduce any figures other than those provided.
If you lack evidence for business KPI outcomes, say so.
"""

result = generate_ai_response(prompt)

if result["success"]:
    print("AI CONNECTION: SUCCESS")
    print("Model:", result["model"])
    print("\nGenerated response:\n")
    print(result["text"])
else:
    print("AI CONNECTION: FAILED")
    print(result["error"])
