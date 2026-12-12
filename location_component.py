# <<<<<<< HEAD
# =======

# import streamlit as st
# >>>>>>> bb8034f53812c3814dfa3c1e5247ebaa95cf7008
# import pandas as pd
# import streamlit as st

# from location_service import get_nearby_reports
# <<<<<<< HEAD
# from utils.geo_lookup import DISTRICTS_77, resolve_place_coordinates
# from warning_engine import generate_warning
# =======
# >>>>>>> bb8034f53812c3814dfa3c1e5247ebaa95cf7008


# import pandas as pd
# import streamlit as st

# from location_service import get_nearby_reports
# from utils.geo_lookup import DISTRICTS_77, resolve_place_coordinates
# from warning_engine import generate_warning

# try:
#     from streamlit_geolocation import streamlit_geolocation
# except ImportError:
#     streamlit_geolocation = None


# def show_location_feature():
#     st.subheader("📍 Nearby Landslide Reports")
#     st.write("Check verified landslide reports near your current location or chosen village/district.")

#     user_lat = None
#     user_lon = None

#     if streamlit_geolocation is not None:
#         method = st.radio(
#             "How would you like to choose your location?",
#             ["📡 Use Browser GPS Location", "📍 Select District / Place Manually"],
#             horizontal=True,
#         )
#     else:
#         method = "📍 Select District / Place Manually"

# <<<<<<< HEAD
#     if method == "📡 Use Browser GPS Location" and streamlit_geolocation is not None:
#         location = streamlit_geolocation()
#         if not location or location.get("latitude") is None:
#             st.info("Please allow location access in your browser, or switch to manual selection.")
#             return
#         user_lat = float(location["latitude"])
#         user_lon = float(location["longitude"])
#         st.success("Your location was detected!")
#     else:
#         col1, col2 = st.columns(2)
#         with col1:
#             district_list = list(DISTRICTS_77.keys())
#             selected_district = st.selectbox(
#                 "Select Your District",
#                 district_list,
#                 index=district_list.index("Sindhupalchok (सिन्धुपाल्चोक)"),
#             )
#         with col2:
#             place = st.text_input("Optional Village / Place Name", placeholder="e.g., Melamchi, Mugling...")
#         user_lat, user_lon, checked_name, warn_msg = resolve_place_coordinates(selected_district, place)
#         if warn_msg:
#             st.warning(warn_msg)
#         st.info(f"Checking reports near: **{checked_name}** (`{user_lat:.4f}, {user_lon:.4f}`)")


#     radius = st.slider(
#         "Search radius (km)",
#         min_value=0.5,
#         max_value=50.0,
#         value=20.0,
#         step=0.5,
#         key="nearby_search_radius"
#     )

#     st.caption(f"Searching for verified reports within {radius:.1f} km.")

#     try:
#         nearby = get_nearby_reports(user_lat, user_lon, radius)

#     except Exception as e:
#         st.error(f"Could not retrieve incident reports: {e}")
#         return

#     st.subheader("Nearby Risk Information")

#     if not nearby:
#         st.info(
#             f"No verified landslide reports found within {radius:.1f} km."
#         )
#         return

#     nearest = nearby[0]
#     distance = nearest["distance_km"]

# <<<<<<< HEAD
#         map_data = pd.DataFrame(
#             [{"lat": user_lat, "lon": user_lon}]
#             + [
#                 {
#                     "lat": float(report["latitude"]),
#                     "lon": float(report["longitude"]),
#                 }
#                 for report in nearby
#             ]
#         )
#         st.map(map_data)
#     else:
#         st.info("No verified landslide reports found within this radius.")
# =======
#     if distance <= 5:
#         st.warning(
#             f"A verified landslide report is very close: {distance} km away. "
#             "Follow local authority guidance."
#         )
#     elif distance <= 10:
#         st.warning(
#             f"A verified landslide report is nearby: {distance} km away. "
#             "Stay informed and follow local authority guidance."
#         )
#     else:
#         st.info(
#             f"The nearest verified landslide report is {distance} km away."
#         )

#     st.write(
#         f"Found {len(nearby)} verified reports within {radius:.1f} km."
#     )

#     for report in nearby:
#         st.markdown("---")
#         st.write(f"**Location:** {report.get('location', 'Unknown')}")
#         st.write(f"**Severity:** {report.get('severity', 'Unknown')}")
#         st.write(f"**Distance:** {report['distance_km']} km")
#         st.write(f"**Date:** {report.get('date', 'Unknown')}")

#     # Prepare map data
#     map_data = pd.DataFrame(
#         [
#             {
#                 "lat": user_lat,
#                 "lon": user_lon,
#                 "color": "#2563eb"
#             }
#         ]
#         + [
#             {
#                 "lat": float(report["latitude"]),
#                 "lon": float(report["longitude"]),
#                 "color": "#ef4444"
#             }
#             for report in nearby
#         ]
#     )

#     # Map legend
#     st.markdown(
#         "🔵 **Blue:** Your current location"
#         " | 🔴 **Red:** Verified landslide reports"
#     )

#     # Display map
#     st.map(
#         map_data,
#         latitude="lat",
#         longitude="lon",
#         color="color"
#     )
# >>>>>>> bb8034f53812c3814dfa3c1e5247ebaa95cf7008



import pandas as pd
import streamlit as st

from location_service import get_nearby_reports
from utils.geo_lookup import DISTRICTS_77, resolve_place_coordinates
from warning_engine import generate_warning

try:
    from streamlit_geolocation import streamlit_geolocation
except ImportError:
    streamlit_geolocation = None


def show_location_feature():
    st.subheader("📍 Nearby Landslide Reports")
    st.write("Check verified landslide reports near your current location or chosen village/district.")

    user_lat = None
    user_lon = None

    if streamlit_geolocation is not None:
        method = st.radio(
            "How would you like to choose your location?",
            ["📡 Use Browser GPS Location", "📍 Select District / Place Manually"],
            horizontal=True,
        )
    else:
        method = "📍 Select District / Place Manually"

    if method == "📡 Use Browser GPS Location" and streamlit_geolocation is not None:
        location = streamlit_geolocation()
        if not location or location.get("latitude") is None:
            st.info("Please allow location access in your browser, or switch to manual selection.")
            return

        user_lat = float(location["latitude"])
        user_lon = float(location["longitude"])
        st.success("Your location was detected!")

    else:
        col1, col2 = st.columns(2)

        with col1:
            district_list = list(DISTRICTS_77.keys())
            selected_district = st.selectbox(
                "Select Your District",
                district_list,
                index=district_list.index("Sindhupalchok (सिन्धुपाल्चोक)"),
            )

        with col2:
            place = st.text_input(
                "Optional Village / Place Name",
                placeholder="e.g., Melamchi, Mugling..."
            )

        user_lat, user_lon, checked_name, warn_msg = resolve_place_coordinates(selected_district, place)

        if warn_msg:
            st.warning(warn_msg)

        st.info(f"Checking reports near: **{checked_name}** (`{user_lat:.4f}, {user_lon:.4f}`)")

    radius = st.slider(
        "Search radius (km)",
        min_value=0.5,
        max_value=50.0,
        value=20.0,
        step=0.5,
        key="nearby_search_radius"
    )

    st.caption(f"Searching for verified reports within {radius:.1f} km.")

    try:
        nearby = get_nearby_reports(user_lat, user_lon, radius)

    except Exception as e:
        st.error(f"Could not retrieve incident reports: {e}")
        return

    st.subheader("Nearby Risk Information")

    if not nearby:
        st.info(
            f"No verified landslide reports found within {radius:.1f} km."
        )
        return

    nearest = nearby[0]
    distance = nearest["distance_km"]

    if distance <= 5:
        st.warning(
            f"A verified landslide report is very close: {distance} km away. "
            "Follow local authority guidance."
        )
    elif distance <= 10:
        st.warning(
            f"A verified landslide report is nearby: {distance} km away. "
            "Stay informed and follow local authority guidance."
        )
    else:
        st.info(
            f"The nearest verified landslide report is {distance} km away."
        )

    st.write(
        f"Found {len(nearby)} verified reports within {radius:.1f} km."
    )

    for report in nearby:
        st.markdown("---")
        st.write(f"**Location:** {report.get('location', 'Unknown')}")
        st.write(f"**Severity:** {report.get('severity', 'Unknown')}")
        st.write(f"**Distance:** {report['distance_km']} km")
        st.write(f"**Date:** {report.get('date', 'Unknown')}")

    # Prepare map data
    map_data = pd.DataFrame(
        [
            {
                "lat": user_lat,
                "lon": user_lon,
                "color": "#2563eb"
            }
        ]
        + [
            {
                "lat": float(report["latitude"]),
                "lon": float(report["longitude"]),
                "color": "#ef4444"
            }
            for report in nearby
        ]
    )

    # Map legend
    st.markdown(
        "🔵 **Blue:** Your current location"
        " | 🔴 **Red:** Verified landslide reports"
    )

    # Display map
    st.map(
        map_data,
        latitude="lat",
        longitude="lon",
        color="color"
    )
