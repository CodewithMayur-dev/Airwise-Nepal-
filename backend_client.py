"""Read the local AIRWISE API for optional observation review."""

import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


def get_json(path, **params):
    url = "http://localhost:8000/api/v1/" + path
    if params:
        url += "?" + urlencode(params)
    with urlopen(url, timeout=15) as response:
        return json.load(response)


def measured_series(station, pollutant, hours=72):
    """Request measured data only; synthetic and model data are excluded."""
    result = get_json("series", station=station, pollutant=pollutant,
                      hours=hours, data_kind="measured")
    if any(p.get("data_kind") != "measured" for p in result.get("points", [])
           if p.get("value") is not None):
        raise ValueError("API returned a non measured value")
    return result
