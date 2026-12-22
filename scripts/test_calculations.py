
from src.data_loader import load_data
from src.impact_calculations import (
    calculate_360_impact,
    calculate_difference_in_differences,
    calculate_kpi_impact,
    calculate_kpi_difference_in_differences
)

data = load_data()

print("\n1. 360 BEHAVIOURAL IMPACT")
print("=" * 60)
print(calculate_360_impact(data).to_string(index=False))

print("\n2. DIFFERENCE-IN-DIFFERENCES")
print("=" * 60)
print(
    calculate_difference_in_differences(data)
    .to_string(index=False)
)

print("\n3. KPI IMPACT")
print("=" * 60)
print(calculate_kpi_impact(data).to_string(index=False))

print("\n4. KPI DIFFERENCE-IN-DIFFERENCES")
print("=" * 60)
print(
    calculate_kpi_difference_in_differences(data)
    .to_string(index=False)
)

print("\nAll calculation functions executed.")
