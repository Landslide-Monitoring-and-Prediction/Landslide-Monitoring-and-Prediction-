
import pandas as pd

df = pd.read_excel(
    "geospatial_data/LandslideDatabase.xlsx",
    sheet_name="hexagon tiles",
    na_values=["<Null>"]
)

print("Columns:")
print(df.columns.tolist())

print("\nSusceptibility statistics:")
print(df["Susceptibility_MEAN"].describe())

print("\nFirst 20 susceptibility values:")
print(df["Susceptibility_MEAN"].head(20))

print("\nUnique values:")
print(df["Susceptibility_MEAN"].nunique())