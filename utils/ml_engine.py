
from functools import lru_cache
from pathlib import Path
import pickle

import numpy as np
import pandas as pd
import shap


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "susceptibility_regressor.pkl"

CORE_FEATURES = [
    "ELEV_MEAN",
    "ELEV_RANGE",
    "ELEV_STD",
    "Slope_MEAN",
    "Slope_MAX",
    "Slope_RANGE",
]

RAW_FEATURES = [
    "ELEV_MEAN",
    "ELEV_MIN",
    "ELEV_MAX",
    "ELEV_RANGE",
    "ELEV_STD",
    "ELEV_PCT90",
    "Slope_MEAN",
    "Slope_MAX",
    "Slope_RANGE",
    "Slope_STD",
    "Slope_PCT90",
    "MeanRainfall_MEAN",
    "MeanRainfall_MIN",
    "MeanRainfall_MAX",
]

MODEL_FEATURES = [
    "ELEV_MEAN",
    "ELEV_MIN",
    "ELEV_MAX",
    "ELEV_RANGE",
    "ELEV_STD",
    "ELEV_PCT90",
    "Slope_MEAN",
    "Slope_MAX",
    "Slope_RANGE",
    "Slope_STD",
    "Slope_PCT90",
    "MeanRainfall_MEAN",
    "Slope_CV",
    "Relief_Ratio",
    "Rainfall_Range",
]

FEATURE_LABELS = {
    "ELEV_MEAN": "Average Elevation (m)",
    "ELEV_MIN": "Lowest Elevation (m)",
    "ELEV_MAX": "Highest Elevation (m)",
    "ELEV_RANGE": "Height Difference: Valley to Peak (m)",
    "ELEV_STD": "Elevation Variation",
    "ELEV_PCT90": "Upper Ridge Elevation (m)",
    "Slope_MEAN": "Average Hill Steepness (°)",
    "Slope_MAX": "Steepest Slope (°)",
    "Slope_RANGE": "Slope Steepness Range (°)",
    "Slope_STD": "Slope Variation",
    "Slope_PCT90": "Steepest Upper Slopes (°)",
    "MeanRainfall_MEAN": "Typical Yearly Rainfall (mm)",
    "Slope_CV": "Slope Unevenness",
    "Relief_Ratio": "Overall Hilliness Ratio",
    "Rainfall_Range": "Rainfall Difference Across Area (mm)",
}


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute engineered terrain and rainfall features."""
    out = df.copy()
    out["Slope_CV"] = out["Slope_STD"] / (out["Slope_MEAN"] + 1e-6)
    out["Relief_Ratio"] = out["ELEV_RANGE"] / (out["ELEV_MAX"] + 1.0)
    out["Rainfall_Range"] = (
        out["MeanRainfall_MAX"] - out["MeanRainfall_MIN"]
    )
    return out


@lru_cache(maxsize=1)
def load_model():
    """Load and cache the trained susceptibility model."""
    with open(MODEL_PATH, "rb") as file:
        return pickle.load(file)


@lru_cache(maxsize=1)
def _get_shap_explainer():
    """Cache the SHAP explainer."""
    model_data = load_model()
    return shap.TreeExplainer(model_data["model"])


def _fill_optional_raw_features(
    input_features: dict,
    model_data: dict,
) -> dict:
    """Validate core features and derive optional raw features."""
    missing_core = [
        feature for feature in CORE_FEATURES
        if feature not in input_features
    ]

    if missing_core:
        raise ValueError(f"Missing required features: {missing_core}")

    filled = dict(input_features)
    medians = model_data.get("raw_feature_medians", {})

    elev_mean = float(filled["ELEV_MEAN"])
    elev_range = float(filled["ELEV_RANGE"])
    slope_mean = float(filled["Slope_MEAN"])
    slope_max = float(filled["Slope_MAX"])

    derived_defaults = {
        "ELEV_MIN": max(0.0, elev_mean - 0.5 * elev_range),
        "ELEV_MAX": elev_mean + 0.5 * elev_range,
        "ELEV_PCT90": elev_mean + 0.35 * elev_range,
        "Slope_STD": max(0.5, 0.35 * slope_mean),
        "Slope_PCT90": min(
            slope_max,
            slope_mean + 0.45 * (slope_max - slope_mean),
        ),
        "MeanRainfall_MEAN": medians.get("MeanRainfall_MEAN", 1450.0),
        "MeanRainfall_MIN": medians.get("MeanRainfall_MIN", 1380.0),
        "MeanRainfall_MAX": medians.get("MeanRainfall_MAX", 1520.0),
    }

    for feature in RAW_FEATURES:
        if feature not in filled or pd.isna(filled[feature]):
            if feature in derived_defaults:
                filled[feature] = derived_defaults[feature]
            elif feature in medians:
                filled[feature] = medians[feature]
            else:
                raise ValueError(f"Missing feature: {feature}")

    return filled


def _compute_percentile(score: float, target_stats: dict) -> float:
    """Estimate the score's percentile among Nepal's hexagon tiles."""
    quantiles = target_stats.get("percentiles")

    if not quantiles:
        t_min = target_stats.get("min", 0.04)
        t_max = target_stats.get("max", 0.44)

        if t_max <= t_min:
            return 50.0

        return float(
            np.clip(
                (score - t_min) / (t_max - t_min) * 100.0,
                0.0,
                100.0,
            )
        )

    pct = float(
        np.searchsorted(quantiles, score, side="right")
        / len(quantiles) * 100.0
    )

    return round(min(100.0, max(0.0, pct)), 1)


def predict_susceptibility(input_features: dict) -> dict:
    """Predict GIS-derived terrain susceptibility and explain its factors."""
    model_data = load_model()
    model = model_data["model"]
    features = model_data["features"]
    raw_features = model_data.get("raw_features", features)

    if set(features) == set(MODEL_FEATURES):
        prepared = _fill_optional_raw_features(
            input_features,
            model_data,
        )

        raw_df = pd.DataFrame(
            [[prepared[feature] for feature in raw_features]],
            columns=raw_features,
        )

        raw_df = raw_df.apply(pd.to_numeric, errors="raise")

        if raw_df.isna().any().any() or not np.isfinite(
            raw_df.to_numpy()
        ).all():
            raise ValueError("All feature inputs must be finite numbers.")

        input_df = engineer_features(raw_df)[features]

    else:
        missing = [
            feature for feature in features
            if feature not in input_features
        ]

        if missing:
            raise ValueError(f"Missing features: {missing}")

        input_df = pd.DataFrame(
            [[input_features[feature] for feature in features]],
            columns=features,
        )

        input_df = input_df.apply(pd.to_numeric, errors="raise")

        if input_df.isna().any().any() or not np.isfinite(
            input_df.to_numpy()
        ).all():
            raise ValueError("All feature inputs must be finite numbers.")

    score = float(model.predict(input_df)[0])

    thresholds = model_data["risk_thresholds"]

    if score < thresholds["low"]:
        risk_level = "Low"
    elif score < thresholds["high"]:
        risk_level = "Moderate"
    else:
        risk_level = "High"

    input_arr = input_df.to_numpy()

    tree_predictions = np.array([
        tree.predict(input_arr)[0]
        for tree in model.estimators_
    ])

    prediction_std = float(np.std(tree_predictions))
    prediction_min = float(np.min(tree_predictions))
    prediction_max = float(np.max(tree_predictions))

    tree_lower = float(np.percentile(tree_predictions, 5))
    tree_upper = float(np.percentile(tree_predictions, 95))

    target_stats = model_data.get("target_stats", {})
    target_std = float(target_stats.get("std", 0.088))

    scale = max(0.02, 0.5 * target_std)

    confidence_pct = round(
        float(
            np.clip(
                100.0 * (1.0 - prediction_std / scale),
                15.0,
                99.0,
            )
        ),
        1,
    )

    if confidence_pct >= 75.0:
        confidence_label = "High Tree Agreement"
    elif confidence_pct >= 50.0:
        confidence_label = "Moderate Tree Agreement"
    else:
        confidence_label = "Low Tree Agreement"

    eval_metrics = model_data.get("evaluation_metrics", {})

    residual_margin = float(
        eval_metrics.get(
            "residual_q90",
            eval_metrics.get("RMSE", 0.012),
        )
    )

    explainer = _get_shap_explainer()
    shap_values = explainer.shap_values(input_df)

    contributions = np.asarray(shap_values).reshape(-1)
    feature_values = input_df.iloc[0].to_dict()

    factor_explanations = []

    for feature, value in zip(features, contributions):
        if value > 0:
            direction = "Increases risk"
        elif value < 0:
            direction = "Lowers risk"
        else:
            direction = "Minimal effect"

        factor_explanations.append({
            "feature": feature,
            "label": FEATURE_LABELS.get(feature, feature),
            "feature_value": round(float(feature_values[feature]), 3),
            "contribution": round(float(value), 5),
            "direction": direction,
        })

    factor_explanations.sort(
        key=lambda item: abs(item["contribution"]),
        reverse=True,
    )

    return {
        "susceptibility_score": round(score, 5),
        "nepal_percentile": _compute_percentile(
            score,
            target_stats,
        ),
        "risk_level": risk_level,
        "prediction_uncertainty": {
            "confidence_pct": confidence_pct,
            "confidence_label": confidence_label,
            "tree_std": round(prediction_std, 5),
            "tree_min": round(prediction_min, 5),
            "tree_max": round(prediction_max, 5),
            "tree_spread_90_low": round(tree_lower, 5),
            "tree_spread_90_high": round(tree_upper, 5),
            "residual_margin_90": round(residual_margin, 5),
        },
        "contributing_factors": factor_explanations,
    }


def build_precautions(
    risk_level: str,
    rain_7d_mm: float = 0.0,
    today_rain_mm: float = 0.0,
    slope_mean: float = 0.0,
    past_incidents: int = 0,
    nearby_verified_count: int = 0,
) -> list:
    """Return prioritized, context-aware safety precautions."""
    base_precautions = {
        "Low": [
            "Keep drains and water channels around your home and fields clear.",
            "Check local weather updates regularly during the monsoon season.",
            "Report small soil cracks or falling stones early on the Report Incident page.",
        ],
        "Moderate": [
            "Watch daily rainfall updates and official weather warnings closely.",
            "Avoid unnecessary travel on steep hill roads during steady rain.",
            "Check nearby slopes for ground cracks, leaning poles or trees, or muddy spring water.",
            "Keep emergency phone numbers, torches, and essential supplies ready.",
        ],
        "High": [
            "Stay away from steep hillsides, riverbanks, and known landslide paths.",
            "Identify a safe open area in case you need to leave quickly.",
            "Listen for warning signs like ground rumbling, cracking sounds, or sudden muddy water.",
            "Follow safety and evacuation instructions from local authorities.",
        ],
        "Very High": [
            "Move to safe open ground away from steep slopes and old landslide areas.",
            "Do not cross flooded streams, mudflow paths, or blocked mountain roads.",
            "Stay in contact with neighbors, ward leaders, and local emergency services.",
            "Do not return near unstable slopes until authorities confirm it is safe.",
        ],
    }

    items = list(
        base_precautions.get(
            risk_level,
            base_precautions["Moderate"],
        )
    )

    if rain_7d_mm >= 100 or today_rain_mm >= 40:
        items.append(
            f"Heavy recent rain ({today_rain_mm:.1f} mm today / "
            f"{rain_7d_mm:.1f} mm over the past 7 days): "
            "remain cautious because saturated soil can stay unstable "
            "after rainfall stops."
        )

    if slope_mean >= 25.0:
        items.append(
            f"Very steep hills ({slope_mean:.1f}° average slope): "
            "avoid standing or sheltering right below or at the top edge "
            "of steep slopes."
        )

    if past_incidents >= 5 or nearby_verified_count > 0:
        items.append(
            "Past landslides have happened in this area: old landslide "
            "soil can slip again during heavy rain."
        )

    return items


def assess_combined_risk(
    tile_row: dict,
    rainfall_summary: dict | None = None,
    nearby_verified_count: int = 0,
) -> dict:
    """
    Combine terrain susceptibility, rainfall triggers, and historical
    incident density into an overall landslide risk assessment.
    """
    model_data = load_model()
    raw_features = model_data.get("raw_features", CORE_FEATURES)

    tile_features = {
        feature: float(tile_row[feature])
        for feature in raw_features
    }

    susceptibility = predict_susceptibility(tile_features)

    slope_mean = float(tile_row.get("Slope_MEAN", 0.0))
    susc_pct = (
        float(susceptibility.get("nepal_percentile", 50.0)) / 100.0
    )

    slope_intensity = float(
        np.clip(slope_mean / 30.0, 0.0, 1.0)
    )

    terrain_idx = 0.55 * susc_pct + 0.45 * slope_intensity

    # Reduce risk contribution on relatively flat terrain.
    slope_gate = float(
        np.clip(slope_mean / 10.0, 0.12, 1.0)
    )

    # Missing rainfall must not be interpreted as dry weather.
    if rainfall_summary is None:
        raise ValueError(
            "Rainfall data is unavailable. "
            "Risk assessment cannot continue."
        )

    rain_info = rainfall_summary

    required_rain_fields = [
        "today_rain_mm",
        "rain_7d_mm",
        "rain_14d_mm",
        "forecast_next_24h_mm",
    ]

    rainfall_values = {}

    for field in required_rain_fields:
        value = rain_info.get(field)

        if value is None or pd.isna(value):
            raise ValueError(
                f"Rainfall data is unavailable for '{field}'. "
                "Risk assessment cannot continue."
            )

        try:
            value = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"Invalid rainfall value for '{field}'."
            ) from error

        if not np.isfinite(value) or value < 0:
            raise ValueError(
                f"Invalid rainfall value for '{field}'. "
                "Rainfall must be finite and non-negative."
            )

        rainfall_values[field] = value

    today_rain = rainfall_values["today_rain_mm"]
    rain_7d = rainfall_values["rain_7d_mm"]
    rain_14d = rainfall_values["rain_14d_mm"]
    forecast_next_24h = rainfall_values["forecast_next_24h_mm"]

    effective_daily = max(today_rain, forecast_next_24h)

    daily_idx = min(1.0, effective_daily / 80.0)
    sat_7d_idx = min(1.0, rain_7d / 180.0)
    sat_14d_idx = min(1.0, rain_14d / 300.0)

    rainfall_trigger = float(
        0.45 * daily_idx
        + 0.35 * sat_7d_idx
        + 0.20 * sat_14d_idx
    )

    sum_incidents = float(
        tile_row.get("Sum incidentno", 0.0) or 0.0
    )

    inv_count = float(
        tile_row.get("Inventory_COUNT", 0.0) or 0.0
    )

    inc_signal = min(
        1.0,
        np.log1p(sum_incidents) / np.log1p(50.0),
    )

    inv_signal = min(1.0, inv_count / 30.0)

    historical_factor = float(
        0.70 * inc_signal + 0.30 * inv_signal
    )

    proximity_boost = (
        min(0.06, 0.02 * nearby_verified_count)
        if nearby_verified_count > 0
        else 0.0
    )

    terrain_component = 0.35 * terrain_idx

    rain_interaction_component = (
        0.50 * (terrain_idx * (0.20 + 0.80 * rainfall_trigger))
    )

    history_component = 0.15 * historical_factor

    combined_0_1 = float(
        np.clip(
            slope_gate * (
                terrain_component
                + rain_interaction_component
                + history_component
                + proximity_boost
            ),
            0.0,
            1.0,
        )
    )

    combined_pct = round(combined_0_1 * 100.0, 1)

    if combined_pct >= 80.0:
        combined_level = "Very High"
    elif combined_pct >= 60.0:
        combined_level = "High"
    elif combined_pct >= 30.0:
        combined_level = "Moderate"
    else:
        combined_level = "Low"

    if rainfall_trigger >= 0.65:
        rainfall_status = "High Rainfall Trigger"
    elif rainfall_trigger >= 0.30:
        rainfall_status = "Moderate Rain"
    elif rainfall_trigger > 0.05:
        rainfall_status = "Light Rain"
    else:
        rainfall_status = "Low Rainfall Trigger"

    precautions = build_precautions(
        risk_level=combined_level,
        rain_7d_mm=rain_7d,
        today_rain_mm=effective_daily,
        slope_mean=slope_mean,
        past_incidents=int(round(sum_incidents)),
        nearby_verified_count=nearby_verified_count,
    )

    return {
        "combined_risk_pct": combined_pct,
        "combined_risk_level": combined_level,
        "rainfall_trigger_pct": round(
            rainfall_trigger * 100.0, 1
        ),
        "rainfall_status": rainfall_status,
        "historical_activity_pct": round(
            historical_factor * 100.0, 1
        ),
        "terrain_component_pct": round(
            slope_gate * terrain_component * 100.0, 1
        ),
        "rainfall_component_pct": round(
            slope_gate * rain_interaction_component * 100.0, 1
        ),
        "history_component_pct": round(
            slope_gate * (
                history_component + proximity_boost
            ) * 100.0, 1
        ),
        "susceptibility": susceptibility,
        "precautions": precautions,
        "tile_stats": {
            "grid_id": tile_row.get("GRID_ID", "Unknown"),
            "elev_mean": round(
                float(tile_row.get("ELEV_MEAN", 0.0)), 1
            ),
            "slope_mean": round(slope_mean, 1),
            "slope_max": round(
                float(tile_row.get("Slope_MAX", 0.0)), 1
            ),
            "mean_annual_rainfall": round(
                float(tile_row.get("MeanRainfall_MEAN", 0.0)), 1
            ),
            "past_incidents": int(round(sum_incidents)),
            "inventory_count": int(round(inv_count)),
            "past_deaths": int(round(
                float(tile_row.get("Sum deathno", 0.0) or 0.0)
            )),
            "nearby_verified_reports": nearby_verified_count,
        },
    }
