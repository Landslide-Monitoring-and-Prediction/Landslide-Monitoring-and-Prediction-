from geopy.geocoders import Nominatim
geolocator = Nominatim(user_agent = "nepal_landslide_monitor")
def get_coordinate(village,district):
    place = f"{village} , {district} , Nepal"
    try:
        result = geolocator.geocode(place , country_codes = "np")
        if result:
            return{"latitude" : result.latitude , "longitude" : result.longitude}
        return None
    except Exception:
        return None