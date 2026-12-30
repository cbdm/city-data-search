"""City centre elevation from the Open-Meteo Elevation API."""

import math

import requests


def elevation_m(latitude, longitude):
    try:
        response = requests.get(
            "https://api.open-meteo.com/v1/elevation",
            params={"latitude": latitude, "longitude": longitude},
            timeout=4,
        )
        response.raise_for_status()
        value = response.json()["elevation"][0]
        if type(value) in (int, float) and math.isfinite(value):
            return round(value)
    except (requests.RequestException, ValueError, IndexError, KeyError, TypeError):
        pass
    return None
