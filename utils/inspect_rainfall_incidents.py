
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_excel(
    BASE_DIR / "geospatial_data" / "LandslideDatabase.xlsx",
    sheet_name="hexagon tiles",
    na_values=["<Null>"]
)

columns = [
    "MeanRainfall_MIN",
    "MeanRainfall_MAX",
    "MeanRainfall_MEAN",
    "Inventory_COUNT",
    "Sum incidentno"
]

# Convert selected columns to numeric
for col in columns:
    df[col] = pd.to_numeric(df[col], errors="coerce")

print("\n========== DATA SUMMARY ==========")

print(df[columns].describe().round(3))

print("\n========== NON-ZERO COUNTS ==========")

for col in columns:
    print(
        f"{col}:",
        (df[col] > 0).sum(),
        "non-zero tiles"
    )

print("\n========== MISSING VALUES ==========")
print(df[columns].isna().sum())

print("\n========== CORRELATION ==========")

print(
    df[columns].corr().round(3)
)
