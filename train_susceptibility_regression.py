
import pickle
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_validate

from utils.ml_engine import MODEL_FEATURES, RAW_FEATURES, engineer_features


BASE_DIR = Path(__file__).resolve().parent

EXCEL_PATH = BASE_DIR / "geospatial_data" / "LandslideDatabase.xlsx"
GEOJSON_PATH = BASE_DIR / "geospatial_data" / "nepal_landslide_grid.geojson"

# Separate experimental model. Your existing model remains untouched.
MODEL_PATH = BASE_DIR / "susceptibility_regressor_spatial_test.pkl"

TARGET = "Susceptibility_MEAN"
BLOCK_SIZE_METERS = 50000


def make_model():
    return RandomForestRegressor(
        n_estimators=300,
        max_features=0.7,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )


def create_spatial_groups(df):
    """Create spatial groups from the centroids of Nepal's grid polygons."""

    if not GEOJSON_PATH.exists():
        raise FileNotFoundError(f"GeoJSON not found: {GEOJSON_PATH}")

    geometry = gpd.read_file(GEOJSON_PATH)

    if "GRID_ID" not in geometry.columns:
        raise ValueError("GeoJSON is missing GRID_ID.")

    if geometry["GRID_ID"].duplicated().any():
        raise ValueError("GeoJSON contains duplicate GRID_ID values.")

    if geometry.crs is None:
        raise ValueError("GeoJSON has no CRS information.")

    geometry = geometry[["GRID_ID", "geometry"]].to_crs("EPSG:6933")

    merged = df[["GRID_ID"]].merge(
        geometry,
        on="GRID_ID",
        how="left",
        validate="one_to_one",
        indicator=True,
    )

    if (merged["_merge"] != "both").any():
        raise ValueError("Some Excel GRID_ID values have no GeoJSON match.")

    if merged.geometry.isna().any() or merged.geometry.is_empty.any():
        raise ValueError("Some grid geometries are missing or empty.")

    centroids = merged.geometry.centroid

    block_x = np.floor(centroids.x / BLOCK_SIZE_METERS).astype(int)
    block_y = np.floor(centroids.y / BLOCK_SIZE_METERS).astype(int)

    groups = (
        block_x.astype(str) + "_" + block_y.astype(str)
    ).to_numpy()

    return groups


def train_and_save_model() -> dict:

    print("Loading landslide dataset...")

    df = pd.read_excel(
        EXCEL_PATH,
        sheet_name="hexagon tiles",
        na_values=["<Null>"],
    )

    required = RAW_FEATURES + [TARGET, "GRID_ID"]
    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing dataset columns: {missing}")

    for col in RAW_FEATURES + [TARGET]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(
        subset=RAW_FEATURES + [TARGET, "GRID_ID"]
    ).copy()

    if df.empty:
        raise ValueError("No valid training rows remain.")

    raw_feature_medians = {
        col: float(df[col].median())
        for col in RAW_FEATURES
    }

    print(f"Valid rows: {len(df)}")
    print("Creating spatial blocks...")

    groups = create_spatial_groups(df)

    n_blocks = len(np.unique(groups))

    if n_blocks < 5:
        raise ValueError(
            f"Only {n_blocks} spatial blocks found. "
            "At least 5 are required for spatial cross-validation."
        )

    print(f"Spatial blocks found: {n_blocks}")

    df = engineer_features(df)

    X = df[MODEL_FEATURES]
    y = df[TARGET]

    # Spatial holdout: entire blocks are kept separate.
    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.2,
        random_state=42,
    )

    train_idx, test_idx = next(
        splitter.split(X, y, groups)
    )

    X_train = X.iloc[train_idx]
    X_test = X.iloc[test_idx]

    y_train = y.iloc[train_idx]
    y_test = y.iloc[test_idx]

    train_groups = groups[train_idx]
    test_groups = groups[test_idx]

    if set(train_groups).intersection(set(test_groups)):
        raise RuntimeError("Spatial leakage detected.")

    print("Running 5-fold spatial cross-validation...")

    cv = GroupKFold(n_splits=5)

    cv_results = cross_validate(
        make_model(),
        X,
        y,
        groups=groups,
        cv=cv,
        scoring={
            "r2": "r2",
            "mae": "neg_mean_absolute_error",
            "rmse": "neg_root_mean_squared_error",
        },
        n_jobs=-1,
    )

    print("Training evaluation model...")

    evaluation_model = make_model()
    evaluation_model.fit(X_train, y_train)

    predictions = evaluation_model.predict(X_test)

    abs_errors = np.abs(
        y_test.to_numpy() - predictions
    )

    mae = float(mean_absolute_error(y_test, predictions))
    rmse = float(np.sqrt(mean_squared_error(y_test, predictions)))
    r2 = float(r2_score(y_test, predictions))

    correlation = spearmanr(
        y_test,
        predictions,
    ).statistic

    spearman_rho = (
        float(correlation)
        if np.isfinite(correlation)
        else None
    )

    within_002_pct = float(
        (abs_errors <= 0.02).mean() * 100
    )

    residual_q90 = float(
        np.percentile(abs_errors, 90)
    )

    cv_r2_mean = float(cv_results["test_r2"].mean())
    cv_r2_std = float(cv_results["test_r2"].std())
    cv_mae_mean = float(-cv_results["test_mae"].mean())
    cv_rmse_mean = float(-cv_results["test_rmse"].mean())

    print("\n========== SPATIAL HOLDOUT EVALUATION ==========")
    print(f"Holdout MAE:          {mae:.5f}")
    print(f"Holdout RMSE:         {rmse:.5f}")
    print(f"Holdout R2:           {r2:.5f}")
    print(f"Holdout Spearman rho: {spearman_rho}")
    print(f"Within +/-0.02:       {within_002_pct:.1f}%")
    print(f"90th percentile error: {residual_q90:.5f}")
    print(f"Training rows:        {len(train_idx)}")
    print(f"Testing rows:         {len(test_idx)}")
    print(f"Training blocks:      {len(np.unique(train_groups))}")
    print(f"Testing blocks:       {len(np.unique(test_groups))}")

    print("\n========== 5-FOLD SPATIAL CV ==========")
    print(f"R2:   {cv_r2_mean:.5f} +/- {cv_r2_std:.5f}")
    print(f"MAE:  {cv_mae_mean:.5f}")
    print(f"RMSE: {cv_rmse_mean:.5f}")

    # Train final experimental model on all valid rows.
    print("\nTraining final model on all valid rows...")

    final_model = make_model()
    final_model.fit(X, y)

    importance = (
        pd.DataFrame({
            "Feature": MODEL_FEATURES,
            "Importance": final_model.feature_importances_,
        })
        .sort_values(
            by="Importance",
            ascending=False,
        )
        .reset_index(drop=True)
    )

    print("\n========== FEATURE IMPORTANCE ==========")
    print(importance.to_string(index=False))

    low_threshold = float(y.quantile(0.33))
    high_threshold = float(y.quantile(0.66))

    percentiles = [
        float(np.percentile(y, q))
        for q in range(101)
    ]

    model_data = {
        "model": final_model,

        "model_type": (
            "RandomForestRegressor (300 trees, "
            "engineered terrain + rainfall features)"
        ),

        "raw_features": RAW_FEATURES,
        "features": MODEL_FEATURES,
        "target": TARGET,

        "raw_feature_medians": raw_feature_medians,

        "risk_thresholds": {
            "low": low_threshold,
            "high": high_threshold,
        },

        "target_stats": {
            "mean": float(y.mean()),
            "std": float(y.std()),
            "min": float(y.min()),
            "max": float(y.max()),
            "q33": low_threshold,
            "q66": high_threshold,
            "percentiles": percentiles,
        },

        "evaluation_metrics": {
            "MAE": mae,
            "RMSE": rmse,
            "R2": r2,
            "Spearman_rho": spearman_rho,
            "within_002_pct": within_002_pct,
            "residual_q90": residual_q90,

            "CV_R2_mean": cv_r2_mean,
            "CV_R2_std": cv_r2_std,
            "CV_MAE_mean": cv_mae_mean,
            "CV_RMSE_mean": cv_rmse_mean,

            "n_train": int(len(train_idx)),
            "n_test": int(len(test_idx)),
            "n_features": int(len(MODEL_FEATURES)),

            "model_type": "RandomForestRegressor (300 trees)",
            "validation_method": (
                "50 km spatial block holdout and GroupKFold"
            ),
            "spatial_block_size_meters": BLOCK_SIZE_METERS,
            "n_spatial_blocks": int(n_blocks),
        },

        "feature_importances": importance.to_dict(
            orient="records"
        ),

        "test_evaluation_sample": {
            "actual": [
                round(float(v), 5)
                for v in y_test.to_numpy()
            ],
            "predicted": [
                round(float(v), 5)
                for v in predictions
            ],
        },
    }

    # Save to a NEW file. Never overwrite the working model.
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model_data, f)

    print("\nExperimental spatial model successfully saved!")
    print(MODEL_PATH)
    print("\nYour original susceptibility_regressor.pkl is untouched.")

    return model_data


if __name__ == "__main__":
    train_and_save_model()
