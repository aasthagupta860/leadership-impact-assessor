from src.data_loader import load_data
from src.application_calculations import calculate_application_impact

data = load_data()

result = calculate_application_impact(data)

print(result.to_string(index=False))