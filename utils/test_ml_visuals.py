import streamlit as st

from utils.ml_engine import load_model, predict_susceptibility
from utils.ml_visuals import display_model_evaluation, display_susceptibility_results

sample_input = {
    "ELEV_MEAN": 1500,
    "ELEV_MIN": 1250,
    "ELEV_MAX": 1750,
    "ELEV_RANGE": 500,
    "ELEV_STD": 100,
    "ELEV_PCT90": 1680,
    "Slope_MEAN": 25,
    "Slope_MAX": 45,
    "Slope_RANGE": 30,
    "Slope_STD": 8,
    "Slope_PCT90": 36,
    "MeanRainfall_MEAN": 1550,
    "MeanRainfall_MIN": 1480,
    "MeanRainfall_MAX": 1620,
}

results = predict_susceptibility(sample_input)
display_susceptibility_results(results)

model_data = load_model()
display_model_evaluation(model_data["evaluation_metrics"], model_data=model_data)
