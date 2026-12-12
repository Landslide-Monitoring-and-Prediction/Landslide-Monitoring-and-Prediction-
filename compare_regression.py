
import pandas as pd
import numpy as np

from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

# 1. Load dataset
BASE_DIR = Path(__file__).resolve().parent

df = pd.read_excel(
    BASE_DIR / "geospatial_data" / "LandslideDatabase.xlsx",
    sheet_name="hexagon tiles",
    na_values=["<Null>"]
)

# 2. Define features

geo_features = [
    "ELEV_MEAN",
    "ELEV_RANGE",
    "ELEV_STD",
    "Slope_MEAN",
    "Slope_MAX",
    "Slope_RANGE"
]

rainfall_features = [
    "MeanRainfall_MIN",
    "MeanRainfall_MAX",
    "MeanRainfall_MEAN"
]

# Model A: Geography only
features_A = geo_features

# Model B: Geography + Rainfall
features_B = geo_features + rainfall_features

target = "Susceptibility_MEAN"

# 3. Convert to numeric
all_features = features_B + [target]

for col in all_features:
    df[col] = pd.to_numeric(
        df[col], errors="coerce"
    )

# Keep rows with all required values
df = df.dropna(subset=all_features).copy()

# 4. Target
X = df[features_B]
y = df[target]

# 5. Split once for both models
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

# 6. Compare models
models = {
    "Model A - Geography only": features_A,
    "Model B - Geography + Rainfall": features_B
}

for name, features in models.items():

    model = RandomForestRegressor(
        n_estimators=200,
        random_state=42,
        n_jobs=-1
    )

    model.fit(
        X_train[features],
        y_train
    )

    predictions = model.predict(
        X_test[features]
    )

    mae = mean_absolute_error(
        y_test, predictions
    )

    rmse = np.sqrt(
        mean_squared_error(y_test, predictions)
    )

    r2 = r2_score(
        y_test, predictions
    )

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    print(f"MAE:  {mae:.5f}")
    print(f"RMSE: {rmse:.5f}")
    print(f"R2:   {r2:.5f}")

    # Feature importance
    importance = pd.DataFrame({
        "Feature": features,
        "Importance": model.feature_importances_
    }).sort_values(
        by="Importance",
        ascending=False
    )

    print("\nFeature Importance:")
    print(importance.to_string(index=False))
