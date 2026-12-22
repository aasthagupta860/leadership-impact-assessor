
from src.data_loader import load_data
from src.impact_calculations import (
    calculate_360_impact,
    calculate_difference_in_differences,
    calculate_kpi_impact,
    calculate_kpi_difference_in_differences,
)
from src.application_calculations import calculate_application_impact
from src.evidence_ladder import calculate_evidence_ladder
from src.roi_calculations import calculate_roi

data = load_data()

calculations = {
    "360 impact": calculate_360_impact(data),
    "360 difference in differences": calculate_difference_in_differences(data),
    "KPI impact": calculate_kpi_impact(data),
    "KPI difference in differences": calculate_kpi_difference_in_differences(data),
    "Application impact": calculate_application_impact(data),
    "Evidence ladder": calculate_evidence_ladder(data),
    "ROI": calculate_roi(data),
}

for name, df in calculations.items():
    print(f"\n--- {name} ---")
    print("Columns:", df.columns.tolist())
    print(df.head(2).to_string(index=False))
