import base64
from io import BytesIO

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd
import streamlit as st

from utils.ml_engine import FEATURE_LABELS, build_precautions, load_model


def _plot_shap_contributions(factors: list) -> None:
    """Render a horizontal bar chart showing which local factors raise or lower risk."""
    top_factors = factors[:10]
    df_plot = pd.DataFrame(top_factors).iloc[::-1]

    labels = [
        f"{row.get('label', row['feature'])} ({row.get('feature_value', '')})"
        if "feature_value" in row
        else row.get("label", row["feature"])
        for _, row in df_plot.iterrows()
    ]
    values = df_plot["contribution"].to_numpy()
    colors = ["#d64545" if v > 0 else "#2a9d8f" for v in values]

    fig, ax = plt.subplots(figsize=(8, max(3.2, len(top_factors) * 0.42)))
    ax.barh(labels, values, color=colors, edgecolor="none", height=0.65)
    ax.axvline(0.0, color="#666666", linewidth=1.0, linestyle="--")
    ax.set_xlabel("Effect on Terrain Risk Score")
    ax.set_title("What Drives Risk Here (Red = Higher Risk, Teal = Lower Risk)")
    ax.grid(axis="x", alpha=0.25)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def display_uncertainty_and_confidence(uncertainty: dict) -> None:
    """Display prediction confidence, expected score range, and model agreement."""
    st.subheader("How Confident Is This Prediction?")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric(
            "Prediction Confidence",
            f"{uncertainty.get('confidence_pct', 'N/A')}%",
            delta=uncertainty.get("confidence_label", ""),
            delta_color="off",
        )
    with c2:
        st.metric(
            "Expected Score Range",
            f"{uncertainty.get('ci_90_low', uncertainty['tree_min']):.3f} – "
            f"{uncertainty.get('ci_90_high', uncertainty['tree_max']):.3f}",
        )
    with c3:
        st.metric("Model Agreement Spread", f"{uncertainty['tree_std']:.4f}")
    with c4:
        margin = uncertainty.get("residual_margin_90")
        st.metric(
            "Typical Error Margin",
            f"±{margin:.4f}" if margin is not None else "N/A",
        )

    c5, c6 = st.columns(2)
    with c5:
        st.metric("Lowest Estimate", f"{uncertainty['tree_min']:.4f}")
    with c6:
        st.metric("Highest Estimate", f"{uncertainty['tree_max']:.4f}")

    st.caption(
        "Our model checks 300 independent decision patterns. Higher confidence means almost all "
        "of them agree closely on the risk score for this area."
    )


def display_contributing_factors(factors: list) -> None:
    """Display local contributing factors visually and in a simple table."""
    st.subheader("What Is Causing This Risk?")
    st.caption(
        "This chart shows how your area's elevation, slope steepness, and yearly rainfall raise "
        "(red) or lower (teal) the natural landslide risk compared to the Nepal average."
    )

    if not factors:
        st.info("No contributing factor details available.")
        return

    _plot_shap_contributions(factors)

    display_rows = []
    for factor in factors:
        display_rows.append(
            {
                "Factor": factor.get("label", factor["feature"]),
                "Local Value": factor.get("feature_value", "-"),
                "Impact on Score": f"{factor['contribution']:+.4f}",
                "Effect": factor["direction"],
            }
        )
    st.dataframe(pd.DataFrame(display_rows), hide_index=True, width="stretch")


def display_susceptibility_results(results: dict) -> None:
    """Display terrain risk score, precautions, contributing factors, and confidence."""
    score = results["susceptibility_score"]
    risk = results["risk_level"]
    percentile = results.get("nepal_percentile")
    uncertainty = results["prediction_uncertainty"]
    factors = results["contributing_factors"]

    st.subheader("Land & Slope Risk Summary")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Terrain Risk Score", f"{score:.4f}")
    with col2:
        st.metric("Terrain Risk Level", risk)
    with col3:
        st.metric("Compared to Nepal", f"Higher than {percentile:.0f}%" if percentile is not None else "N/A")
    with col4:
        st.metric(
            "Prediction Confidence",
            f"{uncertainty.get('confidence_pct', 'N/A')}%",
            delta=uncertainty.get("confidence_label", ""),
            delta_color="off",
        )

    st.caption(
        "This score shows how naturally prone the hillside is based on height, slope steepness, "
        "and typical yearly rainfall."
    )

    st.subheader("Recommended Precautions")
    for precaution in build_precautions(risk_level=risk):
        st.markdown(f"- {precaution}")

    display_contributing_factors(factors)
    display_uncertainty_and_confidence(uncertainty)


def _render_gauge_png_base64(risk_pct: float, accent_color: str) -> str:
    """Render a smooth semi-circular green-to-red gauge meter with centered percentage as base64 PNG."""
    clamped = max(0.0, min(100.0, float(risk_pct)))
    fig, ax = plt.subplots(figsize=(3.4, 2.0), dpi=160)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    # Background grey track (180° down to 0°)
    theta_bg = np.linspace(np.pi, 0.0, 200)
    ax.plot(
        np.cos(theta_bg),
        np.sin(theta_bg),
        color=(0.72, 0.75, 0.80, 0.35),
        linewidth=18,
        solid_capstyle="round",
        zorder=1,
    )

    # Filled gradient arc
    if clamped > 0.5:
        n_pts = max(20, int(clamped * 2))
        end_angle = np.pi * (1.0 - clamped / 100.0)
        theta_fill = np.linspace(np.pi, end_angle, n_pts)
        points = np.array([np.cos(theta_fill), np.sin(theta_fill)]).T.reshape(-1, 1, 2)
        segments = np.concatenate([points[:-1], points[1:]], axis=1)

        cmap = LinearSegmentedColormap.from_list(
            "risk_grad", ["#4cc91f", "#c8d616", "#f97316", "#e11d1d"]
        )
        t_vals = np.linspace(0.0, clamped / 100.0, len(segments))
        lc = LineCollection(segments, cmap=cmap, norm=plt.Normalize(0.0, 1.0), linewidth=18, capstyle="round", zorder=2)
        lc.set_array(t_vals)
        ax.add_collection(lc)

        # Round start & end caps cleanly
        start_rgb = cmap(0.0)
        end_rgb = cmap(clamped / 100.0)
        ax.scatter([np.cos(np.pi), np.cos(end_angle)], [np.sin(np.pi), np.sin(end_angle)],
                   s=260, color=[start_rgb, end_rgb], zorder=3, edgecolors="none")

    ax.text(
        0.0,
        0.22,
        f"{clamped:.1f}%",
        ha="center",
        va="center",
        fontsize=27,
        fontweight="bold",
        color=accent_color,
        zorder=4,
    )

    ax.set_xlim(-1.22, 1.22)
    ax.set_ylim(-0.18, 1.22)
    ax.set_aspect("equal")
    ax.axis("off")
    plt.tight_layout(pad=0.05)

    buf = BytesIO()
    fig.savefig(buf, format="png", transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _build_risk_gauge_card_html(
    risk_pct: float,
    level: str,
    location_name: str,
    headline: str,
    nepali_line: str,
) -> str:
    """Build a centered, high-visibility risk highlight card with a semi-circular gradient gauge."""
    theme = {
        "Low": {
            "badge": "🟢 LOW RISK",
            "accent": "#22c55e",
            "bg": "rgba(34, 197, 94, 0.12)",
            "border": "rgba(34, 197, 94, 0.70)",
        },
        "Moderate": {
            "badge": "🟡 MODERATE RISK — BE CAREFUL",
            "accent": "#f59e0b",
            "bg": "rgba(245, 158, 11, 0.14)",
            "border": "rgba(245, 158, 11, 0.78)",
        },
        "High": {
            "badge": "🔴 HIGH RISK",
            "accent": "#f97316",
            "bg": "rgba(249, 115, 22, 0.15)",
            "border": "rgba(249, 115, 22, 0.85)",
        },
        "Very High": {
            "badge": "🔴 VERY HIGH DANGER",
            "accent": "#ef4444",
            "bg": "rgba(239, 68, 68, 0.17)",
            "border": "rgba(239, 68, 68, 0.90)",
        },
    }.get(
        level,
        {
            "badge": "🟡 MODERATE RISK",
            "accent": "#f59e0b",
            "bg": "rgba(245, 158, 11, 0.14)",
            "border": "rgba(245, 158, 11, 0.78)",
        },
    )

    clamped = max(0.0, min(100.0, float(risk_pct)))
    gauge_b64 = _render_gauge_png_base64(clamped, theme["accent"])

    return f"""
    <div style="
        max-width: 720px;
        margin: 12px auto 22px auto;
        padding: 24px 28px;
        border-radius: 18px;
        background: {theme['bg']};
        border: 2px solid {theme['border']};
        text-align: center;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18);
    ">
        <div style="
            display: inline-block;
            padding: 6px 16px;
            border-radius: 999px;
            background: {theme['accent']};
            color: #ffffff;
            font-weight: 800;
            font-size: 14px;
            letter-spacing: 0.4px;
            margin-bottom: 10px;
        ">
            {theme['badge']} — {clamped:.1f}%
        </div>
        <div style="font-size: 22px; font-weight: 700; margin-bottom: 4px;">
            {location_name}
        </div>
        <div style="margin: 4px auto 6px auto;">
            <img src="data:image/png;base64,{gauge_b64}" alt="Landslide Risk Gauge {clamped:.1f}%" style="width: 240px; max-width: 100%; height: auto;" />
        </div>
        <div style="font-size: 17px; font-weight: 600; line-height: 1.5; margin-top: 2px;">
            {headline}
        </div>
        <div style="font-size: 16px; font-weight: 600; opacity: 0.92; margin-top: 4px;">
            {nepali_line}
        </div>
    </div>
    """


def display_combined_risk_assessment(
    assessment: dict,
    location_name: str,
    rainfall_source: str,
    rainfall_summary: dict | None = None,
) -> None:
    """Display the full landslide risk result in simple, clear language."""
    level = assessment["combined_risk_level"]
    risk_pct = assessment["combined_risk_pct"]
    susc = assessment["susceptibility"]
    uncertainty = susc["prediction_uncertainty"]
    tile = assessment["tile_stats"]

    banner_messages = {
        "Very High": (
            "Steep hillside with heavy rain or past landslide activity. Stay away from slopes and move to safe ground if warned.",
            "(अत्यधिक खतरा! सुरक्षित ठाउँमा जान तयार रहनुहोस्)",
        ),
        "High": (
            "High landslide danger right now. Avoid steep hillsides and watch local alerts closely.",
            "(उच्च जोखिम! भिरालो ठाउँबाट टाढा रहनुहोस्)",
        ),
        "Moderate": (
            "Watch hillsides and road cuts closely, especially if heavy rain starts.",
            "(मध्यम जोखिम! सावधान रहनुहोस्)",
        ),
        "Low": (
            "Low landslide danger under current hillside and weather conditions.",
            "(न्यून जोखिम! हाल सुरक्षित अवस्था)",
        ),
    }

    headline, nepali_line = banner_messages.get(level, banner_messages["Moderate"])
    st.markdown(
        _build_risk_gauge_card_html(
            risk_pct=risk_pct,
            level=level,
            location_name=location_name,
            headline=headline,
            nepali_line=nepali_line,
        ),
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Today's Landslide Risk", f"{level} ({risk_pct:.1f}%)")
    with c2:
        st.metric(
            "Land & Slope Risk Score",
            f"{susc['susceptibility_score']:.3f}",
            delta=f"{susc['risk_level']} (Top {max(0, 100 - int(round(susc['nepal_percentile'])))}% in Nepal)",
            delta_color="off",
        )
    with c3:
        st.metric(
            "Rain Impact Level",
            f"{assessment['rainfall_trigger_pct']:.1f}%",
            delta=assessment["rainfall_status"],
            delta_color="off",
        )
    with c4:
        st.metric(
            "Prediction Confidence",
            f"{uncertainty['confidence_pct']:.1f}%",
            delta=uncertainty["confidence_label"],
            delta_color="off",
        )

    rain_info = rainfall_summary or {}
    st.markdown("##### What Makes Up This Risk Score")
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        st.metric("From Land & Slope", f"{assessment['terrain_component_pct']:.1f} pts")
    with b2:
        st.metric("From Recent Rain", f"{assessment['rainfall_component_pct']:.1f} pts")
    with b3:
        st.metric("From Past Landslides", f"{assessment['history_component_pct']:.1f} pts")
    with b4:
        st.metric(
            "7-Day / Today Rain",
            f"{rain_info.get('rain_7d_mm', 0.0):.1f} / {rain_info.get('today_rain_mm', 0.0):.1f} mm",
            delta=rainfall_source,
            delta_color="off",
        )

    st.caption(
        f"Area Code `{tile['grid_id']}` • Average Height: `{tile['elev_mean']:.0f} m` • "
        f"Average Hill Slope: `{tile['slope_mean']:.1f}°` (Steepest `{tile['slope_max']:.1f}°`) • "
        f"Past Landslides Recorded Here: `{tile['past_incidents']}` • "
        f"Nearby Verified Reports (<20 km): `{tile['nearby_verified_reports']}`"
    )

    st.subheader("🛡️ What You Should Do (Safety Precautions)")
    for item in assessment["precautions"]:
        st.markdown(f"- {item}")

    tab_factors, tab_conf = st.tabs(
        ["📊 What Is Causing This Risk?", "🎯 How Confident Is This Prediction?"]
    )
    with tab_factors:
        display_contributing_factors(susc["contributing_factors"])
    with tab_conf:
        display_uncertainty_and_confidence(uncertainty)


def display_model_evaluation(metrics: dict, model_data: dict | None = None) -> None:
    """Display model accuracy and validation charts in clear language for villagers & researchers."""
    st.subheader("How Accurate Is Our Prediction Model?")

    if model_data is None:
        try:
            model_data = load_model()
        except Exception:
            model_data = None

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Accuracy Match (R²)", f"{metrics['R2'] * 100:.1f}%", delta=f"R² = {metrics['R2']:.4f}", delta_color="off")
    with c2:
        st.metric("Average Error (MAE)", f"{metrics['MAE']:.4f}")
    with c3:
        st.metric("Root Mean Error (RMSE)", f"{metrics['RMSE']:.4f}")

    c4, c5, c6 = st.columns(3)
    with c4:
        rho = metrics.get("Spearman_rho")
        st.metric("Ranking Match (Spearman)", f"{rho:.4f}" if rho is not None else "N/A")
    with c5:
        if "CV_R2_mean" in metrics:
            st.metric(
                "5-Fold Validation Match",
                f"{metrics['CV_R2_mean'] * 100:.1f}%",
                delta=f"±{metrics['CV_R2_std'] * 100:.2f}%",
                delta_color="off",
            )
    with c6:
        within = metrics.get("within_002_pct")
        st.metric(
            "Very Close Predictions (±0.02)",
            f"{within:.1f}%" if within is not None else "N/A",
        )

    st.caption(
        f"Tested on {metrics.get('n_test', 'unseen')} areas across Nepal after learning from "
        f"{metrics.get('n_train', 'training')} areas using elevation, slope steepness, and rainfall patterns."
    )

    if model_data:
        col_left, col_right = st.columns(2)

        sample = model_data.get("test_evaluation_sample")
        if sample and sample.get("actual") and sample.get("predicted"):
            with col_left:
                actual = np.array(sample["actual"])
                predicted = np.array(sample["predicted"])
                fig, ax = plt.subplots(figsize=(5.5, 4.2))
                ax.scatter(actual, predicted, alpha=0.55, s=20, color="#264653", label="Test Areas")
                lims = [min(actual.min(), predicted.min()), max(actual.max(), predicted.max())]
                ax.plot(lims, lims, "r--", linewidth=1.2, label="Perfect Match Line")
                ax.set_xlabel("Reference Landslide Risk Score")
                ax.set_ylabel("Model Predicted Score")
                ax.set_title("Test Areas: Reference vs. Predicted Score")
                ax.legend()
                ax.grid(alpha=0.25)
                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)

        importances = model_data.get("feature_importances")
        if importances:
            with col_right:
                imp_df = pd.DataFrame(importances).head(10).iloc[::-1]
                readable_names = [FEATURE_LABELS.get(f, f) for f in imp_df["Feature"]]
                fig, ax = plt.subplots(figsize=(6.2, 4.2))
                ax.barh(readable_names, imp_df["Importance"], color="#2a9d8f", height=0.65)
                ax.set_xlabel("Importance Share")
                ax.set_title("Top Factors Used by the Model Across Nepal")
                ax.grid(axis="x", alpha=0.25)
                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)
