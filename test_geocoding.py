
from geopy.geocoders import Nominatim

geolocator = Nominatim(
    user_agent="nepal_landslide_diagnostic",
    timeout=15
)

tests = [
    "Jure, Sindhupalchok, Nepal",
    "Khimane, Achham, Nepal",
    "Achham, Nepal",
    "Sindhupalchok, Nepal"
]

for place in tests:
    print("\nSearching:", place)

    try:
        results = geolocator.geocode(
            place,
            country_codes="np",
            addressdetails=True,
            exactly_one=False,
            limit=5
        )

        if results:
            for result in results:
                print("Name:", result.address)
                print("Coordinates:", result.latitude, result.longitude)
                print("Address details:", result.raw.get("address", {}))
        else:
            print("No results returned.")

    except Exception as e:
        print("ERROR:", repr(e))
