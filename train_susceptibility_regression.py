import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate, train_test_split

from utils.ml_engine import MODEL_FEATURES, RAW_FEATURES, engineer_features

BASE_DIR = Path(__file__).resolve().parent


def train_and_save_model() -> dict:
    df = pd.read_excel(
        BASE_DIR / "geospatial_data" / "LandslideDatabase.xlsx",
        sheet_name="hexagon tiles",
        na_values=["<Null>"],
    )

    target = "Susceptibility_MEAN"

    for col in RAW_FEATURES + [target]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=RAW_FEATURES + [target]).copy()
    raw_feature_medians = {col: float(df[col].median()) for col in RAW_FEATURES}

    df = engineer_features(df)

    X = df[MODEL_FEATURES]
    y = df[target]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_estimator = RandomForestRegressor(
        n_estimators=300,
        max_features=0.7,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    cv_results = cross_validate(
        cv_estimator,
        X,
        y,
        cv=cv,
        scoring={
            "r2": "r2",
            "mae": "neg_mean_absolute_error",
            "rmse": "neg_root_mean_squared_error",
        },
        n_jobs=-1,
    )

    model = RandomForestRegressor(
        n_estimators=300,
        max_features=0.7,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    abs_errors = np.abs(y_test.to_numpy() - predictions)

    mae = float(mean_absolute_error(y_test, predictions))
    rmse = float(np.sqrt(mean_squared_error(y_test, predictions)))
    r2 = float(r2_score(y_test, predictions))
    spearman_rho = float(spearmanr(y_test, predictions).statistic)
    within_002_pct = float((abs_errors <= 0.02).mean() * 100.0)
    residual_q90 = float(np.percentile(abs_errors, 90))

    print("\n========== REGRESSION MODEL EVALUATION ==========")
    print(f"Holdout MAE:          {mae:.5f}")
    print(f"Holdout RMSE:         {rmse:.5f}")
    print(f"Holdout R2 Score:     {r2:.5f}")
    print(f"Holdout Spearman rho: {spearman_rho:.5f}")
    print(f"Within +/-0.02:       {within_002_pct:.1f}%")
    print(f"90th Pct Abs Error:   {residual_q90:.5f}")
    print(
        f"5-Fold CV R2:         {cv_results['test_r2'].mean():.5f} "
        f"(+/- {cv_results['test_r2'].std():.5f})"
    )
    print(f"5-Fold CV MAE:        {-cv_results['test_mae'].mean():.5f}")
    print(f"5-Fold CV RMSE:       {-cv_results['test_rmse'].mean():.5f}")

    importance = (
        pd.DataFrame(
            {
                "Feature": MODEL_FEATURES,
                "Importance": model.feature_importances_,
            }
        )
        .sort_values(by="Importance", ascending=False)
        .reset_index(drop=True)
    )

    print("\n========== FEATURE IMPORTANCE ==========")
    print(importance.to_string(index=False))

    low_threshold = float(y.quantile(0.33))
    high_threshold = float(y.quantile(0.66))
    percentiles = [float(np.percentile(y, q)) for q in range(101)]

    model_data = {
        "model": model,
        "model_type": "RandomForestRegressor (300 trees, engineered terrain + rainfall features)",
        "raw_features": RAW_FEATURES,
        "features": MODEL_FEATURES,
        "target": target,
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
            "CV_R2_mean": float(cv_results["test_r2"].mean()),
            "CV_R2_std": float(cv_results["test_r2"].std()),
            "CV_MAE_mean": float(-cv_results["test_mae"].mean()),
            "CV_RMSE_mean": float(-cv_results["test_rmse"].mean()),
            "n_train": int(len(X_train)),
            "n_test": int(len(X_test)),
            "n_features": int(len(MODEL_FEATURES)),
            "model_type": "RandomForestRegressor (300 trees)",
        },
        "feature_importances": importance.to_dict(orient="records"),
        "test_evaluation_sample": {
            "actual": [round(float(v), 5) for v in y_test.to_numpy()],
            "predicted": [round(float(v), 5) for v in predictions],
        },
    }

    model_path = BASE_DIR / "susceptibility_regressor.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(model_data, f)

    print("\nModel successfully saved!")
    print(model_path)
    return model_data


if __name__ == "__main__":
    train_and_save_model()
