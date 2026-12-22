from src.data_loader import load_data
from src.data_validator import validate_data

data = load_data()

issues = validate_data(data)

print("\nDATA VALIDATION REPORT")
print("=" * 60)

if issues.empty:
    print("No data issues found.")
else:
    print(issues.to_string(index=False))

print("\nTotal issues identified:", len(issues))
print("\nValidation completed.")
