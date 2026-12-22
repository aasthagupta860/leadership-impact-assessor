
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

files = [
    "participants.csv",
    "ratings_360.csv",
    "kpis.csv",
    "participant_estimates.csv",
    "kpi_value_assumptions.csv",
    "costs.csv",
    "application_log.csv"
]

print("\nLEADERSHIP IMPACT ASSESSOR")
print("=" * 55)

for filename in files:
    path = DATA_DIR / filename

    print(f"\nFILE: {filename}")
    print("-" * 55)

    if not path.exists():
        print("ERROR: File not found!")
        continue

    df = pd.read_csv(path)

    print("Rows:", len(df))
    print("Columns:", list(df.columns))

    print("\nMissing values:")
    print(df.isnull().sum()[lambda x: x > 0])

    print("\nDuplicate rows:", df.duplicated().sum())

    print("\nFirst 3 records:")
    print(df.head(3).to_string(index=False))

print("\nInspection completed.")
