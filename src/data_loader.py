
from pathlib import Path
import pandas as pd

# Project data directory
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# All required CSV files
REQUIRED_FILES = [
    "participants.csv",
    "ratings_360.csv",
    "kpis.csv",
    "participant_estimates.csv",
    "kpi_value_assumptions.csv",
    "costs.csv",
    "application_log.csv"
]


def load_data():
    """
    Load all seven CSV files without modifying
    the original data.
    """

    datasets = {}

    for filename in REQUIRED_FILES:

        file_path = DATA_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Required file not found: {filename}"
            )

        datasets[filename.replace(".csv", "")] = (
            pd.read_csv(file_path)
        )

    return datasets
