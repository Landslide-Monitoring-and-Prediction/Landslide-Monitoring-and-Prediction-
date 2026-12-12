from utils.ml_engine import assess_combined_risk, predict_susceptibility

# 1. Test full-feature susceptibility prediction
sample_area = {
    "ELEV_MEAN": 2500,
    "ELEV_MIN": 1600,
    "ELEV_MAX": 3400,
    "ELEV_RANGE": 1800,
    "ELEV_STD": 350,
    "ELEV_PCT90": 3100,
    "Slope_MEAN": 30,
    "Slope_MAX": 65,
    "Slope_RANGE": 60,
    "Slope_STD": 10,
    "Slope_PCT90": 45,
    "MeanRainfall_MEAN": 1650,
    "MeanRainfall_MIN": 1520,
    "MeanRainfall_MAX": 1780,
}

result = predict_susceptibility(sample_area)

print("\n========== SUSCEPTIBILITY ==========")
print("Score:", result["susceptibility_score"])
print("Nepal Percentile:", result["nepal_percentile"])
print("Risk:", result["risk_level"])

print("\n========== MODEL CONFIDENCE & UNCERTAINTY ==========")
uncertainty = result["prediction_uncertainty"]
print("Confidence:", f"{uncertainty['confidence_pct']}% ({uncertainty['confidence_label']})")
print("90% Tree Interval:", uncertainty["ci_90_low"], "to", uncertainty["ci_90_high"])
print("Tree standard deviation:", uncertainty["tree_std"])
print("Minimum tree prediction:", uncertainty["tree_min"])
print("Maximum tree prediction:", uncertainty["tree_max"])

print("\n========== TOP CONTRIBUTING FACTORS ==========")
for factor in result["contributing_factors"][:6]:
    print(
        factor["label"],
        f"({factor['feature_value']})",
        "| Contribution:",
        factor["contribution"],
        "|",
        factor["direction"],
    )

# 2. Test backward compatibility with 6-feature legacy dict
legacy_result = predict_susceptibility(
    {
        "ELEV_MEAN": 2500,
        "ELEV_RANGE": 1800,
        "ELEV_STD": 350,
        "Slope_MEAN": 30,
        "Slope_MAX": 65,
        "Slope_RANGE": 60,
    }
)
assert "susceptibility_score" in legacy_result

# 3. Test combined terrain + rainfall risk assessment
tile_mock = dict(sample_area)
tile_mock.update({"GRID_ID": "TEST-01", "Sum incidentno": 12, "Inventory_COUNT": 15, "Sum deathno": 3})

combined_dry = assess_combined_risk(
    tile_mock,
    rainfall_summary={"today_rain_mm": 0.0, "rain_7d_mm": 0.0, "rain_14d_mm": 0.0},
)
combined_heavy = assess_combined_risk(
    tile_mock,
    rainfall_summary={"today_rain_mm": 75.0, "rain_7d_mm": 180.0, "rain_14d_mm": 260.0},
)
print("\n========== COMBINED RISK (DRY vs HEAVY RAIN) ==========")
print("Dry:", combined_dry["combined_risk_pct"], combined_dry["combined_risk_level"])
print("Heavy:", combined_heavy["combined_risk_pct"], combined_heavy["combined_risk_level"])
assert combined_heavy["combined_risk_pct"] > combined_dry["combined_risk_pct"]
