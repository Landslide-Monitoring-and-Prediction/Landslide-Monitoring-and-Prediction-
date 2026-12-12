
# import pandas as pd

# df = pd.read_excel(
#     "geospatial_data/LandslideDatabase.xlsx",
#     sheet_name="hexagon tiles",
#     na_values=["<Null>"]
# )

# # 1. Display all column names
# print("\n========== DATASET COLUMNS ==========")
# print(df.columns.tolist())

# # 2. Dataset dimensions
# print("\n========== DATASET SIZE ==========")
# print("Rows:", df.shape[0])
# print("Columns:", df.shape[1])

# # 3. Check important columns
# important_columns = [
#     "ELEV_MEAN",
#     "ELEV_RANGE",
#     "ELEV_STD",
#     "Slope_MEAN",
#     "Slope_MAX",
#     "Slope_RANGE",
#     "Inventory_COUNT",
#     "Susceptibility_MEAN",
#     "sum_incide"
# ]

# print("\n========== IMPORTANT COLUMN INFORMATION ==========")

# for col in important_columns:
#     if col in df.columns:
#         print(f"\n{col}")
#         print("Data type:", df[col].dtype)
#         print("Missing values:", df[col].isna().sum())
#         print("Unique values:", df[col].nunique())
#         print(df[col].describe())

# # 4. Check correlation between numerical columns
# print("\n========== CORRELATION WITH SUSCEPTIBILITY ==========")

# if "Susceptibility_MEAN" in df.columns:
#     correlations = df.corr(numeric_only=True)[
#         "Susceptibility_MEAN"
#     ].sort_values(ascending=False)

#     print(correlations)

# # 5. Check possible incident distribution
# if "sum_incide" in df.columns:
#     print("\n========== LANDSLIDE INCIDENT DISTRIBUTION ==========")
#     print((df["sum_incide"] > 0).value_counts())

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