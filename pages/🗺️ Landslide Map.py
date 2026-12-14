import streamlit as st
from streamlit_folium import st_folium

from landslide import createmap


st.subheader("🗺️ Nepal Landslide Map")

try:
    map_object = createmap()

    if map_object is not None:
        st_folium(
            map_object,
            width=None,
            height=600,
            returned_objects=[]
        )
    else:
        st.warning("The landslide map could not be created.")

except Exception as e:
    st.error(f"Unable to load the landslide map: {e}")
