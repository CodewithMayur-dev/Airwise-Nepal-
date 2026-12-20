"""Current IQAir city AQI. No school-level or measurement provenance is inferred."""

import json
import math
import socket
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


class IQAirError(ValueError):
    """A display-safe provider error without request URLs or credentials."""

    def __init__(self, message, code="invalid_response"):
        super().__init__(message)
        self.code = code


def valid_coordinates(lat, lon):
    return (all(isinstance(v, (int, float)) and not isinstance(v, bool)
                and math.isfinite(v) for v in (lat, lon))
            and -90 <= lat <= 90 and -180 <= lon <= 180)


def distance_km(lat1, lon1, lat2, lon2):
    """Haversine distance using the mean Earth radius, 6371.0088 km."""
    if not valid_coordinates(lat1, lon1) or not valid_coordinates(lat2, lon2):
        raise ValueError("Invalid coordinates")
    a, b = math.radians(lat1), math.radians(lat2)
    dlat, dlon = b - a, math.radians(lon2 - lon1)
    h = math.sin(dlat / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(dlon / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(min(1, max(0, h))))


def validate_location(requested_city, requested_coordinates, result, tolerance_km=None):
    """Validate against an explicitly approved tolerance. None means no policy approved."""
    def outcome(status, explanation, distance=None):
        return {"status": status, "explanation": explanation, "distance_km": distance}

    if result["country"].strip().casefold() != "nepal":
        return outcome("country_mismatch", "IQAir returned a country other than Nepal.")
    if result["city"].strip().casefold() != requested_city.strip().casefold():
        return outcome("city_mismatch", "IQAir returned a different city or locality.")
    coordinates = result.get("coordinates")
    if coordinates is None:
        return outcome("coordinates_missing", "IQAir did not return coordinates.")
    if not isinstance(coordinates, (tuple, list)) or len(coordinates) != 2 or not valid_coordinates(*coordinates):
        return outcome("coordinates_invalid", "IQAir returned invalid coordinates.")
    if not valid_coordinates(*requested_coordinates):
        return outcome("reference_unverified", "Requested coordinates could not be validated.")
    distance = distance_km(*requested_coordinates, *coordinates)
    if tolerance_km is None or not math.isfinite(tolerance_km) or tolerance_km < 0:
        return outcome("distance_unverified", "No approved distance tolerance is configured.", distance)
    if distance > tolerance_km:
        return outcome("distance_exceeded", "Returned coordinates exceed the approved tolerance.", distance)
    return outcome("valid_match", "City, country and distance match the approved policy.", distance)


def parse_city_response(payload):
    if not isinstance(payload, dict) or payload.get("status") != "success":
        code = payload.get("data", {}).get("message") if isinstance(payload, dict) and isinstance(payload.get("data"), dict) else None
        if code in ("call_limit_reached", "too_many_requests"):
            raise IQAirError("IQAir request limit reached. Try again later.", "rate_limit")
        raise IQAirError("IQAir could not return data. Check the key and plan.", "provider_error")
    try:
        data = payload["data"]
        pollution = data["current"]["pollution"]
        aqi = pollution["aqius"]
        if isinstance(aqi, bool) or not isinstance(aqi, (int, float)) or not 0 <= aqi <= 1000:
            raise ValueError
        timestamp = datetime.fromisoformat(pollution["ts"].replace("Z", "+00:00"))
        if timestamp.tzinfo is None or timestamp > datetime.now(timezone.utc):
            raise ValueError
        city, country = data["city"], data["country"]
        if not isinstance(city, str) or not city or not isinstance(country, str) or not country:
            raise ValueError
        location = data.get("location")
        raw = location.get("coordinates") if isinstance(location, dict) else None
        # GeoJSON coordinates are longitude, latitude.
        coordinates = (raw[1], raw[0]) if isinstance(raw, list) and len(raw) == 2 else None
        return {"city": city, "country": country, "aqi_us": aqi,
                "coordinates": coordinates, "provider": "IQAir",
                "retrieved_at": datetime.now(timezone.utc),
                "timestamp": timestamp, "main_pollutant": pollution.get("mainus")}
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        raise IQAirError("IQAir returned incomplete or invalid city data.") from None


def fetch_city_aqi(latitude, longitude, api_key):
    if not api_key:
        raise IQAirError("Configure an IQAir API key first.", "missing_key")
    query = urlencode({"lat": latitude, "lon": longitude, "key": api_key})
    try:
        with urlopen("https://api.airvisual.com/v2/nearest_city?" + query, timeout=20) as response:
            payload = json.load(response)
    except HTTPError as error:
        if error.code == 429:
            raise IQAirError("IQAir request limit reached. Try again later.", "rate_limit") from None
        raise IQAirError("IQAir returned an HTTP error.", "http_error") from None
    except (TimeoutError, socket.timeout):
        raise IQAirError("IQAir request timed out.", "timeout") from None
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise IQAirError("IQAir request timed out.", "timeout") from None
        raise IQAirError("IQAir request failed. Check connectivity.", "request_failed") from None
    except (OSError, ValueError):
        raise IQAirError("IQAir response could not be read.", "invalid_response") from None
    return parse_city_response(payload)
