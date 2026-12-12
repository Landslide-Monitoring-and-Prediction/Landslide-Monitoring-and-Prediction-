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
    with open(image_path, "rb") as f:
        encoded_image = base64.b64encode(f.read()).decode()

    st.markdown(
        f"""
        <style>

        /* Background across the entire main page */
        [data-testid="stAppViewContainer"] {{
            background:
                linear-gradient(
                    rgba(8, 20, 22, 0.42),
                    rgba(8, 20, 22, 0.58)
                ),
                url("data:image/jpeg;base64,{encoded_image}");

            background-size: cover !important;
            background-position: center center !important;
            background-repeat: no-repeat !important;
            background-attachment: fixed !important;
        }}

        /* Keep the existing sidebar appearance */
        [data-testid="stSidebar"] {{
            background-color: #172321;
        }}

        /* Transparent main content */
        [data-testid="stMain"] {{
            background: transparent !important;
        }}

        .block-container {{
            padding-top: 3rem;
            padding-bottom: 2rem;
        }}

        /* Hero */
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

        /* Section heading */
        .section-title {{
            color: white;
            font-size: 27px;
            font-weight: 700;
            margin-bottom: 20px;
        }}

        /* Feature cards */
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

        <p class="tagline">
            Monitor. Report. Stay Informed.
        </p>

        <p class="description">
            Explore historical landslide information, discover reported
            incidents and support better awareness of landslide activity
            across Nepal.
        </p>
    </div>
    """)

    st.html("""
    <div class="section-title">Explore the Platform</div>
    """)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.html("""
        <div class="feature">
            <h3>🛡️ Predict Risk</h3>
            <p>
            Check today's landslide risk for your village or district using hill steepness,
            live rainfall, clear safety steps, and prediction confidence.
            </p>
        </div>
        """)

    with col2:
        st.html("""
        <div class="feature">
            <h3>🌧️ Rainfall & Incidents</h3>
            <p>
            View past rainfall trends across Nepal and see how rainfall levels
            compare with recorded landslide incidents.
            </p>
        </div>
        """)

    with col3:
        st.html("""
        <div class="feature">
            <h3>🗺️ Landslide Map & Reports</h3>
            <p>
            Explore historical landslide records on Nepal's hexagonal grid,
            check nearby alerts, and report new incidents.
            </p>
        </div>
        """)

    st.divider()

    st.html("""
    <div class="section-title">Get Started</div>
    <p style="color:white; font-size:16px;">
    Choose Dashboard, Landslide Map, Report Incident, Predict Risk,
    Nearby Landslides, or Rainfall & Incidents from the navigation sidebar.
    </p>
    """)

    st.divider()

    st.html("""
    <p class="small-note">
    LandslideWatch Nepal is an informational platform.
    Historical records and model predictions should not be
    treated as official emergency warnings.
    </p>
    """)


pg = st.navigation(
    [
        st.Page(show_home_page, title="LandslideWatch Nepal", icon="🌏", default=True),
        st.Page(str(BASE_DIR / "pages" / "🏡 Dashboard.py"), title="Dashboard", icon="🏡"),
        st.Page(str(BASE_DIR / "pages" / "🗺️ Landslide Map.py"), title="Landslide Map", icon="🗺️"),
        st.Page(str(BASE_DIR / "pages" / "🚨 Report Incident.py"), title="Report Incident", icon="🚨"),
        st.Page(str(BASE_DIR / "pages" / "🛡️ Predict Risk.py"), title="Predict Risk", icon="🛡️"),
        st.Page(str(BASE_DIR / "pages" / "🧭Nearby_Landslides.py"), title="Nearby Landslides", icon="🧭"),
        st.Page(str(BASE_DIR / "pages" / "🌧️ Rainfall & Incidents.py"), title="Rainfall & Incidents", icon="🌧️"),
    ]
)
pg.run()
