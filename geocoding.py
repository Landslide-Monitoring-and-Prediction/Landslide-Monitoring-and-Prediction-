from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

geolocator = Nominatim(
    user_agent="nepal_landslide_monitor",
    timeout=15
)


def get_coordinate(location, district):

    try:
        # First, search for the specific location
        place = f"{location}, {district}, Nepal"
        print("SEARCHING FOR LOCATION:", place)

        result = geolocator.geocode(
            place,
            country_codes="np",
            addressdetails=True
        )

        if result:
            address = result.raw.get("address", {})

            print("LOCATION RESULT:", result.address)
            print("ADDRESS DETAILS:", address)

            # Reject results from a different district
            address_text = " ".join(
                str(value) for value in address.values()
            ).lower()

            if district.lower() in address_text:
                print("Verified location:", result.address)

                return {
                    "latitude": result.latitude,
                    "longitude": result.longitude
                }

            print("Location result does not match district.")

        # If location search fails, search for the district
        print("FALLING BACK TO DISTRICT:", district)

        district_result = geolocator.geocode(
            f"{district}, Nepal",
            country_codes="np",
            addressdetails=True
        )

        if district_result:
            print("DISTRICT RESULT:", district_result.address)

            return {
                "latitude": district_result.latitude,
                "longitude": district_result.longitude
            }

        print("District not found:", district)
        return None

    except (GeocoderTimedOut, GeocoderServiceError) as e:
        print("Geocoding error:", e)
        return None
