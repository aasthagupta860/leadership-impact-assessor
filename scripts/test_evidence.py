from src.data_loader import load_data
from src.evidence_ladder import calculate_evidence_ladder

data = load_data()

result = calculate_evidence_ladder(data)

print(result.to_string(index=False))