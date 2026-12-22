
from src.data_loader import load_data
from src.roi_calculations import calculate_roi

data = load_data()

result = calculate_roi(data)

print(result.to_string(index=False))
