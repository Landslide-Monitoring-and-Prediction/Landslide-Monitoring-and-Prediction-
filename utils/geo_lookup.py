from pathlib import Path

import geopandas as gpd
import pandas as pd
from geopy.geocoders import Nominatim
from shapely.geometry import Point

BASE_DIR = Path(__file__).resolve().parent.parent

DISTRICTS_77 = {
    "Achham (अछाम)": (29.11, 81.30),
    "Arghakhanchi (अर्घाखाँची)": (27.95, 83.15),
    "Baglung (बागलुङ)": (28.27, 83.58),
    "Baitadi (बैतडी)": (29.53, 80.50),
    "Bajhang (बझाङ)": (29.55, 81.18),
    "Bajura (बाजुरा)": (29.45, 81.55),
    "Banke (बाँके)": (28.15, 81.75),
    "Bara (बारा)": (27.05, 85.05),
    "Bardiya (बर्दिया)": (28.30, 81.40),
    "Bhaktapur (भक्तपुर)": (27.67, 85.43),
    "Bhojpur (भोजपुर)": (27.17, 87.05),
    "Chitwan (चितवन)": (27.53, 84.35),
    "Dadeldhura (डडेलधुरा)": (29.30, 80.58),
    "Dailekh (दैलेख)": (28.85, 81.72),
    "Dang (दाङ)": (28.05, 82.30),
    "Darchula (दार्चुला)": (29.85, 80.55),
    "Dhading (धादिङ)": (27.90, 84.90),
    "Dhankuta (धनकुटा)": (26.98, 87.35),
    "Dhanusha (धनुषा)": (26.82, 85.95),
    "Dolakha (दोलखा)": (27.75, 86.17),
    "Dolpa (डोल्पा)": (29.00, 82.90),
    "Doti (डोटी)": (29.27, 80.95),
    "Eastern Rukum (पूर्वी रुकुम)": (28.60, 82.65),
    "Gorkha (गोरखा)": (28.00, 84.63),
    "Gulmi (गुल्मी)": (28.08, 83.25),
    "Humla (हुम्ला)": (29.97, 81.83),
    "Ilam (इलाम)": (26.91, 87.93),
    "Jajarkot (जाजरकोट)": (28.70, 82.20),
    "Jhapa (झापा)": (26.63, 87.90),
    "Jumla (जुम्ला)": (29.27, 82.18),
    "Kailali (कैलाली)": (28.70, 80.90),
    "Kalikot (कालिकोट)": (29.15, 81.62),
    "Kanchanpur (कञ्चनपुर)": (28.83, 80.32),
    "Kapilvastu (कपिलवस्तु)": (27.57, 83.05),
    "Kaski (कास्की)": (28.26, 83.97),
    "Kathmandu (काठमाडौँ)": (27.71, 85.32),
    "Kavrepalanchok (काभ्रेपलाञ्चोक)": (27.62, 85.55),
    "Khotang (खोटाङ)": (27.20, 86.80),
    "Lalitpur (ललितपुर)": (27.66, 85.32),
    "Lamjung (लमजुङ)": (28.23, 84.38),
    "Mahottari (महोत्तरी)": (26.85, 85.80),
    "Makwanpur (मकवानपुर)": (27.43, 85.03),
    "Manang (मनाङ)": (28.67, 84.02),
    "Morang (मोरङ)": (26.65, 87.45),
    "Mugu (मुगु)": (29.55, 82.15),
    "Mustang (मुस्ताङ)": (28.95, 83.85),
    "Myagdi (म्याग्दी)": (28.45, 83.50),
    "Nawalparasi East (नवलपुर)": (27.65, 84.12),
    "Nawalparasi West (परासी)": (27.53, 83.67),
    "Nuwakot (नुवाकोट)": (27.92, 85.17),
    "Okhaldhunga (ओखलढुङ्गा)": (27.32, 86.50),
    "Palpa (पाल्पा)": (27.87, 83.55),
    "Panchthar (पाँचथर)": (27.13, 87.80),
    "Parbat (पर्वत)": (28.23, 83.70),
    "Parsa (पर्सा)": (27.15, 84.85),
    "Pyuthan (प्यूठान)": (28.10, 82.87),
    "Ramechhap (रामेछाप)": (27.33, 86.08),
    "Rasuwa (रसुवा)": (28.18, 85.37),
    "Rautahat (रौतहट)": (26.98, 85.30),
    "Rolpa (रोल्पा)": (28.30, 82.65),
    "Rupandehi (रुपन्देही)": (27.50, 83.45),
    "Salyan (सल्यान)": (28.38, 82.17),
    "Sankhuwasabha (सङ्खुवासभा)": (27.55, 87.25),
    "Saptari (सप्तरी)": (26.60, 86.75),
    "Sarlahi (सर्लाही)": (26.95, 85.55),
    "Sindhuli (सिन्धुली)": (27.25, 85.97),
    "Sindhupalchok (सिन्धुपाल्चोक)": (27.95, 85.68),
    "Siraha (सिराहा)": (26.65, 86.20),
    "Solukhumbu (सोलुखुम्बु)": (27.70, 86.70),
    "Sunsari (सुनसरी)": (26.68, 87.17),
    "Surkhet (सुर्खेत)": (28.60, 81.63),
    "Syangja (स्याङ्जा)": (28.10, 83.87),
    "Tanahun (तनहुँ)": (27.93, 84.25),
    "Taplejung (ताप्लेजुङ)": (27.35, 87.67),
    "Terhathum (तेह्रथुम)": (27.12, 87.55),
    "Udayapur (उदयपुर)": (26.90, 86.65),
    "Western Rukum (पश्चिमी रुकुम)": (28.63, 82.45),
}


def load_nepal_grid_and_db() -> tuple[pd.DataFrame, gpd.GeoDataFrame]:
    """Load the Nepal hexagon attributes table and GeoJSON geometries."""
    df = pd.read_excel(
        BASE_DIR / "geospatial_data" / "LandslideDatabase.xlsx",
        sheet_name="hexagon tiles",
        na_values=["<Null>"],
    )
    grid = gpd.read_file(BASE_DIR / "geospatial_data" / "nepal_landslide_grid.geojson")
    return df, grid


def resolve_place_coordinates(
    selected_district: str, custom_place: str = ""
) -> tuple[float, float, str, str | None]:
    """Resolve district + optional place name into (lat, lon, label, warning_msg)."""
    lat, lon = DISTRICTS_77[selected_district]
    checked_name = selected_district
    warning_msg = None

    if custom_place.strip():
        try:
            geolocator = Nominatim(user_agent="landslide_watch_nepal")
            location = geolocator.geocode(
                f"{custom_place.strip()}, Nepal", country_codes="np", timeout=5
            )
            if location:
                lat, lon = location.latitude, location.longitude
                checked_name = f"{custom_place.strip()} ({selected_district})"
            else:
                warning_msg = (
                    f"Could not find '{custom_place.strip()}'; using {selected_district} center."
                )
        except Exception:
            warning_msg = f"Geocoder unavailable; using {selected_district} center."

    return float(lat), float(lon), checked_name, warning_msg


def match_hexagon_tile(
    latitude: float, longitude: float, grid: gpd.GeoDataFrame, df: pd.DataFrame
) -> dict | None:
    """Find the containing hexagon tile (or nearest within ~20 km for border points)."""
    point = Point(longitude, latitude)
    matched = grid[grid.contains(point)]

    if matched.empty:
        distances = grid.geometry.distance(point)
        nearest_idx = distances.idxmin()
        if float(distances.loc[nearest_idx]) <= 0.2:
            matched = grid.loc[[nearest_idx]]
        else:
            return None

    grid_id = matched.iloc[0]["GRID_ID"]
    hex_rows = df[df["GRID_ID"] == grid_id]
    if hex_rows.empty:
        return None
    return hex_rows.iloc[0].to_dict()
