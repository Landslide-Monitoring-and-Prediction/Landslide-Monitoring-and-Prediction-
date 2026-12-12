
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_excel(
    BASE_DIR / "geospatial_data" / "LandslideDatabase.xlsx",
    sheet_name="hexagon tiles",
    na_values=["<Null>"]
)

print("\n========== DATE-RELATED COLUMNS ==========")

keywords = ["date", "year", "month", "time", "day"]

date_columns = [
    col for col in df.columns
    if any(word in col.lower() for word in keywords)
]

print(date_columns)

print("\n========== INCIDENT-RELATED COLUMNS ==========")

incident_columns = [
    col for col in df.columns
    if any(word in col.lower() for word in ["incident", "inventory"])
]

print(incident_columns)

print("\n========== SAMPLE DATA ==========")

for col in date_columns + incident_columns:
    print(f"\nColumn: {col}")
    print(df[col].head(10).to_string(index=False))
    print("Non-null values:", df[col].notna().sum())
