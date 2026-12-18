
import base64
from io import BytesIO
from html import escape

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd
import streamlit as st

from utils.ml_engine import FEATURE_LABELS, build_precautions, load_model


def _plot_shap_contributions(factors: list) -> None:
    """Render a horizontal bar chart of local feature contributions."""

    if not factors:
        st.info("No contributing factor details available.")
        return

    top_factors = factors[:10]
    df_plot = pd.DataFrame(top_factors).iloc[::-1]

    labels = [
        f"{row.get('label', row.get('feature', 'Unknown'))} "
        f"({row.get('feature_value', '')})"
        if "feature_value" in row
        else row.get("label", row.get("feature", "Unknown"))
        for _, row in df_plot.iterrows()
    ]

    values = df_plot["contribution"].to_numpy()
    colors = ["#d64545" if value > 0 else "#2a9d8f" for value in values]

    fig, ax = plt.subplots(figsize=(8, max(3.2, len(top_factors) * 0.42)))
    ax.barh(labels, values, color=colors, edgecolor="none", height=0.65)
    ax.axvline(0.0, color="#666666", linewidth=1.0, linestyle="--")
    ax.set_xlabel("Effect on Terrain Susceptibility Score")
    ax.set_title("Factors Affecting This Area's Score")
    ax.grid(axis="x", alpha=0.25)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def display_uncertainty_and_confidence(uncertainty: dict) -> None:
    """
    Display model tree agreement and prediction spread.

    Tree spread and residual margin are descriptive uncertainty indicators.
    They are not statistically validated confidence intervals.
    """

    st.subheader("Model Agreement and Prediction Uncertainty")

    agreement = uncertainty.get("confidence_pct")
    agreement_label = uncertainty.get(
        "confidence_label", "Agreement unavailable"
    )

    low = uncertainty.get(
        "tree_spread_90_low",
        uncertainty.get("tree_min")
    )
    high = uncertainty.get(
        "tree_spread_90_high",
        uncertainty.get("tree_max")
    )

    tree_std = uncertainty.get("tree_std")
    margin = uncertainty.get("residual_margin_90")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Tree Agreement Indicator",
            f"{agreement:.1f}%" if agreement is not None else "N/A",
            delta=agreement_label,
            delta_color="off",
        )

    with c2:
        if low is not None and high is not None:
            st.metric(
                "Central Tree Prediction Spread",
                f"{low:.3f} – {high:.3f}",
            )
        else:
            st.metric("Central Tree Prediction Spread", "N/A")

    with c3:
        st.metric(
            "Tree Prediction Standard Deviation",
            f"{tree_std:.4f}" if tree_std is not None else "N/A",
        )

    with c4:
        st.metric(
            "Historical Residual Margin",
            f"±{margin:.4f}" if margin is not None else "N/A",
        )

    c5, c6 = st.columns(2)

    with c5:
        st.metric(
            "Lowest Tree Estimate",
            f"{uncertainty['tree_min']:.4f}"
            if uncertainty.get("tree_min") is not None else "N/A",
        )

    with c6:
        st.metric(
            "Highest Tree Estimate",
            f"{uncertainty['tree_max']:.4f}"
            if uncertainty.get("tree_max") is not None else "N/A",
        )

    st.caption(
        "Tree agreement describes how closely the model's individual trees "
        "agree. The prediction spread and historical residual margin are "
        "descriptive indicators, not guaranteed confidence intervals or "
        "proof of real-world prediction accuracy."
    )


def display_contributing_factors(factors: list) -> None:
    """Display local contributing factors visually and in a table."""

    st.subheader("What Is Affecting This Area's Score?")

    st.caption(
        "The chart shows how individual input features contribute to the "
        "model's terrain susceptibility score. Positive and negative "
        "contributions indicate their direction of influence on the model."
    )

    if not factors:
        st.info("No contributing factor details available.")
        return

    _plot_shap_contributions(factors)

    display_rows = []

    for factor in factors:
        display_rows.append({
            "Factor": factor.get("label", factor.get("feature", "Unknown")),
            "Local Value": factor.get("feature_value", "-"),
            "Impact on Score": f"{factor.get('contribution', 0):+.4f}",
            "Effect": factor.get("direction", "Unknown"),
        })

    st.dataframe(
        pd.DataFrame(display_rows),
        hide_index=True,
        width="stretch",
    )


def display_susceptibility_results(results: dict) -> None:
    """Display terrain susceptibility results, factors, and precautions."""

    score = results["susceptibility_score"]
    risk = results["risk_level"]
    percentile = results.get("nepal_percentile")
    uncertainty = results["prediction_uncertainty"]
    factors = results.get("contributing_factors", [])

    st.subheader("Land and Slope Susceptibility Summary")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Terrain Susceptibility Score", f"{score:.4f}")

    with col2:
        st.metric("Terrain Susceptibility Level", risk)

    with col3:
        st.metric(
            "Nepal Comparison",
            f"Higher than {percentile:.0f}%"
            if percentile is not None else "N/A",
        )

    with col4:
        agreement = uncertainty.get("confidence_pct")
        st.metric(
            "Tree Agreement Indicator",
            f"{agreement:.1f}%" if agreement is not None else "N/A",
            delta=uncertainty.get("confidence_label", ""),
            delta_color="off",
        )

    st.caption(
        "This score estimates relative terrain susceptibility from the "
        "model's input features. It does not predict the exact time of a "
        "future landslide."
    )

    st.subheader("Recommended Precautions")

    for precaution in build_precautions(risk_level=risk):
        st.markdown(f"- {precaution}")

    display_contributing_factors(factors)
    display_uncertainty_and_confidence(uncertainty)


def _render_gauge_png_base64(risk_pct: float, accent_color: str) -> str:
    """Render a semi-circular risk gauge as a base64 PNG."""

    clamped = max(0.0, min(100.0, float(risk_pct)))

    fig, ax = plt.subplots(figsize=(3.4, 2.0), dpi=160)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    theta_bg = np.linspace(np.pi, 0.0, 200)

    ax.plot(
        np.cos(theta_bg),
        np.sin(theta_bg),
        color=(0.72, 0.75, 0.80, 0.35),
        linewidth=18,
        solid_capstyle="round",
        zorder=1,
    )

    if clamped > 0.5:
        n_pts = max(20, int(clamped * 2))
        end_angle = np.pi * (1.0 - clamped / 100.0)

        theta_fill = np.linspace(np.pi, end_angle, n_pts)

        points = np.array([
            np.cos(theta_fill),
            np.sin(theta_fill),
        ]).T.reshape(-1, 1, 2)

        segments = np.concatenate(
            [points[:-1], points[1:]],
            axis=1,
        )

        cmap = LinearSegmentedColormap.from_list(
            "risk_grad",
            ["#4cc91f", "#c8d616", "#f97316", "#e11d1d"],
        )

        t_vals = np.linspace(
            0.0,
            clamped / 100.0,
            len(segments),
        )

        lc = LineCollection(
            segments,
            cmap=cmap,
            norm=plt.Normalize(0.0, 1.0),
            linewidth=18,
            capstyle="round",
            zorder=2,
        )

        lc.set_array(t_vals)
        ax.add_collection(lc)

        start_rgb = cmap(0.0)
        end_rgb = cmap(clamped / 100.0)

        ax.scatter(
            [np.cos(np.pi), np.cos(end_angle)],
            [np.sin(np.pi), np.sin(end_angle)],
            s=260,
            color=[start_rgb, end_rgb],
            zorder=3,
            edgecolors="none",
        )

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

    fig.savefig(
        buf,
        format="png",
        transparent=True,
        bbox_inches="tight",
        pad_inches=0.02,
    )

    plt.close(fig)

    return base64.b64encode(buf.getvalue()).decode("ascii")


def _build_risk_gauge_card_html(
    risk_pct: float,
    level: str,
    location_name: str,
    headline: str,
    nepali_line: str,
) -> str:
    """Build the combined risk highlight card."""

    theme = {
        "Low": {
            "badge": "LOW RISK",
            "accent": "#22c55e",
            "bg": "rgba(34, 197, 94, 0.12)",
            "border": "rgba(34, 197, 94, 0.70)",
        },
        "Moderate": {
            "badge": "MODERATE RISK",
            "accent": "#f59e0b",
            "bg": "rgba(245, 158, 11, 0.14)",
            "border": "rgba(245, 158, 11, 0.78)",
        },
        "High": {
            "badge": "HIGH RISK",
            "accent": "#f97316",
            "bg": "rgba(249, 115, 22, 0.15)",
            "border": "rgba(249, 115, 22, 0.85)",
        },
        "Very High": {
            "badge": "VERY HIGH RISK",
            "accent": "#ef4444",
            "bg": "rgba(239, 68, 68, 0.17)",
            "border": "rgba(239, 68, 68, 0.90)",
        },
    }.get("{}".format(level), {
        "badge": "MODERATE RISK",
        "accent": "#f59e0b",
        "bg": "rgba(245, 158, 11, 0.14)",
        "border": "rgba(245, 158, 11, 0.78)",
    })

    clamped = max(0.0, min(100.0, float(risk_pct)))
    gauge_b64 = _render_gauge_png_base64(clamped, theme["accent"])

    safe_location = escape(str(location_name))
    safe_headline = escape(str(headline))
    safe_nepali_line = escape(str(nepali_line))

    nepali_html = (
        f'<div style="font-size: 16px; font-weight: 600; margin-top: 4px;">'
        f'{safe_nepali_line}</div>'
        if safe_nepali_line.strip()
        else ""
    )

    html = f"""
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
            margin-bottom: 10px;
        ">
            {theme['badge']} - {clamped:.1f}%
        </div>
        <div style="font-size: 22px; font-weight: 700; margin-bottom: 4px;">
            {safe_location}
        </div>
        <div style="margin: 4px auto 6px auto;">
            <img
                src="data:image/png;base64,{gauge_b64}"
                alt="Landslide risk gauge"
                style="width: 240px; max-width: 100%; height: auto;"
            />
        </div>
        <div style="
            font-size: 17px;
            font-weight: 600;
            line-height: 1.5;
            margin-top: 2px;
        ">
            {safe_headline}
        </div>
        {nepali_html}
    </div>
    """

    return "\n".join(
        line.strip() for line in html.splitlines() if line.strip()
    )


def display_combined_risk_assessment(
    assessment: dict,
    location_name: str,
    rainfall_source: str,
    rainfall_summary: dict | None = None,
) -> None:
    """Display the combined landslide risk assessment."""

    level = assessment["combined_risk_level"]
    risk_pct = assessment["combined_risk_pct"]
    susc = assessment["susceptibility"]
    uncertainty = susc["prediction_uncertainty"]
    tile = assessment["tile_stats"]

    banner_messages = {
        "Very High": (
            "High concern. Stay away from steep slopes and follow official warnings.",
            "",
        ),
        "High": (
            "Elevated concern. Avoid steep hillsides and monitor local alerts.",
            "",
        ),
        "Moderate": (
            "Remain cautious near hillsides and road cuts, especially during heavy rain.",
            "",
        ),
        "Low": (
            "The model indicates a lower risk under the assessed conditions. "
            "Continue following local safety guidance.",
            "",
        ),
    }

    headline, nepali_line = banner_messages.get(
        level,
        banner_messages["Moderate"],
    )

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
        st.metric(
            "Combined Risk Assessment",
            f"{level} ({risk_pct:.1f}%)",
        )

    with c2:
        percentile = susc.get("nepal_percentile")

        st.metric(
            "Land and Slope Susceptibility",
            f"{susc['susceptibility_score']:.3f}",
            delta=(
                f"{susc['risk_level']} "
                f"(Higher than {percentile:.0f}% in Nepal)"
                if percentile is not None
                else susc["risk_level"]
            ),
            delta_color="off",
        )

    with c3:
        st.metric(
            "Rainfall Trigger Indicator",
            f"{assessment['rainfall_trigger_pct']:.1f}%",
            delta=assessment["rainfall_status"],
            delta_color="off",
        )

    with c4:
        agreement = uncertainty.get("confidence_pct")

        st.metric(
            "Tree Agreement Indicator",
            f"{agreement:.1f}%" if agreement is not None else "N/A",
            delta=uncertainty.get("confidence_label", ""),
            delta_color="off",
        )

    rain_info = rainfall_summary or {}

    st.markdown("##### What Makes Up This Risk Score")

    b1, b2, b3, b4 = st.columns(4)

    with b1:
        st.metric(
            "Land and Slope Contribution",
            f"{assessment['terrain_component_pct']:.1f} pts",
        )

    with b2:
        st.metric(
            "Recent Rainfall Contribution",
            f"{assessment['rainfall_component_pct']:.1f} pts",
        )

    with b3:
        st.metric(
            "Historical Landslide Contribution",
            f"{assessment['history_component_pct']:.1f} pts",
        )

    with b4:
        rain_7d = rain_info.get("rain_7d_mm")
        today_rain = rain_info.get("today_rain_mm")

        if rain_7d is not None and today_rain is not None:
            rain_display = f"{rain_7d:.1f} / {today_rain:.1f} mm"
        else:
            rain_display = "Unavailable"

        st.metric(
            "7-Day / Today's Rainfall",
            rain_display,
            delta=rainfall_source,
            delta_color="off",
        )

    st.caption(
        f"Area Code `{tile['grid_id']}` | "
        f"Average Height: `{tile['elev_mean']:.0f} m` | "
        f"Average Slope: `{tile['slope_mean']:.1f}°` | "
        f"Steepest Slope: `{tile['slope_max']:.1f}°` | "
        f"Historical Incidents: `{tile['past_incidents']}` | "
        f"Nearby Verified Reports (<20 km): "
        f"`{tile['nearby_verified_reports']}`"
    )

    st.subheader("Safety Precautions")

    for item in assessment["precautions"]:
        st.markdown(f"- {item}")

    tab_factors, tab_uncertainty = st.tabs([
        "Contributing Factors",
        "Model Agreement and Uncertainty",
    ])

    with tab_factors:
        display_contributing_factors(
            susc.get("contributing_factors", [])
        )

    with tab_uncertainty:
        display_uncertainty_and_confidence(uncertainty)


def display_model_evaluation(
    metrics: dict,
    model_data: dict | None = None,
) -> None:
    """Display regression evaluation metrics and validation charts."""

    st.subheader("Model Evaluation")

    if model_data is None:
        try:
            model_data = load_model()
        except Exception:
            model_data = None

    r2 = metrics.get("R2")
    mae = metrics.get("MAE")
    rmse = metrics.get("RMSE")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric(
            "R² Score",
            f"{r2:.4f}" if r2 is not None else "N/A",
        )

    with c2:
        st.metric(
            "Mean Absolute Error",
            f"{mae:.4f}" if mae is not None else "N/A",
        )

    with c3:
        st.metric(
            "Root Mean Squared Error",
            f"{rmse:.4f}" if rmse is not None else "N/A",
        )

    c4, c5, c6 = st.columns(3)

    with c4:
        rho = metrics.get("Spearman_rho")

        st.metric(
            "Spearman Rank Correlation",
            f"{rho:.4f}" if rho is not None else "N/A",
        )

    with c5:
        cv_mean = metrics.get("CV_R2_mean")
        cv_std = metrics.get("CV_R2_std")

        if cv_mean is not None:
            st.metric(
                "5-Fold Cross-Validation R²",
                f"{cv_mean:.4f}",
                delta=(
                    f"±{cv_std:.4f}"
                    if cv_std is not None else None
                ),
                delta_color="off",
            )
        else:
            st.metric("5-Fold Cross-Validation R²", "N/A")

    with c6:
        within = metrics.get("within_002_pct")

        st.metric(
            "Predictions Within ±0.02",
            f"{within:.1f}%" if within is not None else "N/A",
        )

    st.caption(
        "These metrics describe performance on the evaluation data. "
        "Random train/test splits and ordinary cross-validation do not "
        "establish how well the model generalizes to geographically "
        "unseen areas."
    )

    if model_data:
        col_left, col_right = st.columns(2)

        sample = model_data.get("test_evaluation_sample")

        if (
            sample
            and sample.get("actual")
            and sample.get("predicted")
        ):
            with col_left:
                actual = np.array(sample["actual"])
                predicted = np.array(sample["predicted"])

                fig, ax = plt.subplots(figsize=(5.5, 4.2))

                ax.scatter(
                    actual,
                    predicted,
                    alpha=0.55,
                    s=20,
                    color="#264653",
                    label="Test Areas",
                )

                lims = [
                    min(actual.min(), predicted.min()),
                    max(actual.max(), predicted.max()),
                ]

                ax.plot(
                    lims,
                    lims,
                    "r--",
                    linewidth=1.2,
                    label="Perfect Match Line",
                )

                ax.set_xlabel("Reference Susceptibility Score")
                ax.set_ylabel("Model Predicted Score")
                ax.set_title("Reference vs. Predicted Scores")
                ax.legend()
                ax.grid(alpha=0.25)

                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)

        importances = model_data.get("feature_importances")

        if importances:
            with col_right:
                imp_df = (
                    pd.DataFrame(importances)
                    .head(10)
                    .iloc[::-1]
                )

                readable_names = [
                    FEATURE_LABELS.get(feature, feature)
                    for feature in imp_df["Feature"]
                ]

                fig, ax = plt.subplots(figsize=(6.2, 4.2))

                ax.barh(
                    readable_names,
                    imp_df["Importance"],
                    color="#2a9d8f",
                    height=0.65,
                )

                ax.set_xlabel("Feature Importance")
                ax.set_title("Most Influential Model Features")
                ax.grid(axis="x", alpha=0.25)

                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)
