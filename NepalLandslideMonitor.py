
import base64
from pathlib import Path

import streamlit as st

BASE_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="LandslideWatch Nepal",
    page_icon="🌏",
    layout="wide",
)


def show_home_page():
    image_path = BASE_DIR / "assets" / "Nepp.png"

    if image_path.exists():
        with open(image_path, "rb") as image_file:
            encoded_image = base64.b64encode(
                image_file.read()
            ).decode("utf-8")

        background_style = f"""
            background:
                linear-gradient(
                    rgba(8, 20, 22, 0.42),
                    rgba(8, 20, 22, 0.58)
                ),
                url("data:image/png;base64,{encoded_image}");
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
            background-attachment: fixed;
        """
    else:
        background_style = "background-color: #172321;"

    st.markdown(
        f"""
        <style>
        [data-testid="stAppViewContainer"] {{
            {background_style}
        }}

        [data-testid="stSidebar"] {{
            background-color: #172321;
        }}

        [data-testid="stMain"] {{
            background: transparent !important;
        }}

        .block-container {{
            padding-top: 3rem;
            padding-bottom: 2rem;
        }}

        .hero {{
            padding: 35px 10px 55px 10px;
            color: white;
        }}

        .hero h1 {{
            color: white;
            font-size: 48px;
            font-weight: 800;
            margin-bottom: 12px;
        }}

        .tagline {{
            color: #a6edc6;
            font-size: 23px;
            font-weight: bold;
        }}

        .description {{
            color: white;
            font-size: 18px;
            line-height: 1.7;
            max-width: 720px;
        }}

        .section-title {{
            color: white;
            font-size: 27px;
            font-weight: 700;
            margin-bottom: 20px;
        }}

        .feature {{
            background: rgba(15, 36, 33, 0.88);
            border: 1px solid rgba(166, 237, 198, 0.4);
            border-radius: 16px;
            padding: 25px;
            min-height: 185px;
        }}

        .feature h3 {{
            color: #a6edc6;
            font-size: 21px;
        }}

        .feature p {{
            color: #f1f5f2;
            font-size: 15px;
            line-height: 1.6;
        }}

        .small-note {{
            color: white;
            font-size: 13px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.html("""
    <div class="hero">
        <h1>🌏 LandslideWatch Nepal</h1>
        <p class="tagline">Monitor. Report. Stay Informed.</p>
        <p class="description">
            Explore historical landslide information, discover reported
            incidents and support better awareness of landslide activity
            across Nepal.
        </p>
    </div>
    """)

    st.html('<div class="section-title">Explore the Platform</div>')

    col1, col2, col3 = st.columns(3)

    with col1:
        st.html("""
        <div class="feature">
            <h3>🛡️ Predict Risk</h3>
            <p>
                Explore terrain susceptibility and combined risk assessments
                using terrain information, rainfall and historical records.
            </p>
        </div>
        """)

    with col2:
        st.html("""
        <div class="feature">
            <h3>🌧️ Rainfall & Incidents</h3>
            <p>
                View historical rainfall trends and explore their
                relationship with recorded landslide incidents.
            </p>
        </div>
        """)

    with col3:
        st.html("""
        <div class="feature">
            <h3>🗺️ Landslide Map & Reports</h3>
            <p>
                Explore historical landslide records, check reported
                incidents and submit new reports.
            </p>
        </div>
        """)

    st.divider()

    st.html("""
    <div class="section-title">Get Started</div>
    <p style="color:white; font-size:16px;">
        Choose a feature from the navigation sidebar to explore the platform.
    </p>
    """)

    st.divider()

    st.html("""
    <p class="small-note">
        LandslideWatch Nepal is an informational platform.
        Historical records and model predictions are not official
        emergency warnings. Always follow local authorities and
        official safety guidance.
    </p>
    """)


pg = st.navigation(
    [
        st.Page(
            show_home_page,
            title="LandslideWatch Nepal",
            icon="🌏",
            default=True,
        ),
        st.Page(
            str(BASE_DIR / "pages" / "🏡 Dashboard.py"),
            title="Dashboard",
            icon="🏡",
        ),
        st.Page(
            str(BASE_DIR / "pages" / "🗺️ Landslide Map.py"),
            title="Landslide Map",
            icon="🗺️",
        ),
        st.Page(
            str(BASE_DIR / "pages" / "🚨 Report Incident.py"),
            title="Report Incident",
            icon="🚨",
        ),
        st.Page(
            str(BASE_DIR / "pages" / "🛡️ Verify Reports.py"),
            title="Verify Reports",
            icon="🛡️",
        ),
        st.Page(
            str(BASE_DIR / "pages" / "🛡️ Predict Risk.py"),
            title="Predict Risk",
            icon="🛡️",
        ),
        st.Page(
            str(BASE_DIR / "pages" / "🧭Nearby_Landslides.py"),
            title="Nearby Landslides",
            icon="🧭",
        ),
        st.Page(
            str(BASE_DIR / "pages" / "🌧️ Rainfall & Incidents.py"),
            title="Rainfall & Incidents",
            icon="🌧️",
        ),
    ]
)

pg.run()
