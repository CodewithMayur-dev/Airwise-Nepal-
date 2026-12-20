"""OpenAQ v3 observation adapter. Provider IDs must be explicitly matched."""

from datetime import datetime, timedelta, timezone
import time

import httpx

from ..config import get_settings
from ..normalization import canonical_pollutant, convert_unit, to_utc


class AdapterUnavailable(RuntimeError):
    pass


def _request(path: str, params: dict | None = None) -> dict:
    settings = get_settings()
    if not settings.openaq_enabled:
        raise AdapterUnavailable("OPENAQ_API_KEY is not configured")
    for attempt in range(max(1, settings.max_retries + 1)):
        try:
            response = httpx.get(
                settings.openaq_base_url.rstrip("/") + "/" + path.lstrip("/"),
                params=params, headers={"X-API-Key": settings.openaq_api_key},
                timeout=settings.fetch_timeout_seconds,
            )
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            if attempt >= settings.max_retries:
                raise AdapterUnavailable(f"OpenAQ request failed ({type(exc).__name__})") from exc
            time.sleep(min(2 ** attempt, 4))
    raise AdapterUnavailable("OpenAQ request failed")


def list_locations(latitude: float, longitude: float, radius_m: int = 25000,
                   limit: int = 100) -> list[dict]:
    return _request("locations", {"coordinates": f"{latitude},{longitude}",
                                 "radius": radius_m, "limit": limit}).get("results", [])


def location_sensors(location_id: str) -> list[dict]:
    return _request(f"locations/{location_id}/sensors").get("results", [])


def recent_history_records(station_key: str, provider_station_id: str, *,
                           sensors_id: int, hours: int = 72) -> list[dict]:
    """Fetch hourly aggregates for one sensor using its own parameter metadata."""
    settings = get_settings()
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(hours=min(hours, settings.snapshot_max_hours))
    records = []
    for page in range(1, 101):
        payload = _request(f"sensors/{sensors_id}/hours", {
            "datetime_from": start.isoformat(), "datetime_to": end.isoformat(),
            "limit": 1000, "page": page,
        })
        rows = payload.get("results", [])
        for row in rows:
            parameter = row.get("parameter") or {}
            try:
                pollutant = canonical_pollutant(parameter.get("name", ""))
                unit = parameter.get("units")
                period = row.get("period") or {}
                stamp = (period.get("datetimeFrom") or {}).get("utc")
                if not unit or not stamp or row.get("value") is None:
                    continue
                value, canonical = convert_unit(float(row["value"]), unit, pollutant)
                observed = to_utc(stamp)
                if not start <= observed < end:
                    continue
            except (ValueError, TypeError):
                continue
            records.append({
                "station_key": station_key, "pollutant": pollutant,
                "value": value, "unit": canonical, "averaging_period": "1h",
                "data_kind": "measured", "observed_at_utc": observed,
                "retrieved_at_utc": datetime.now(timezone.utc), "unit_stated": True,
                "source_key": "openaq",
                "original_ref": f"openaq:locations/{provider_station_id}/sensors/{sensors_id}",
            })
        if len(rows) < 1000:
            return records
    raise AdapterUnavailable("OpenAQ pagination limit reached; narrow the time window")


def latest_records(station_key: str, provider_station_id: str) -> list[dict]:
    records = []
    for sensor in location_sensors(provider_station_id):
        records.extend(recent_history_records(
            station_key, provider_station_id, sensors_id=int(sensor["id"]), hours=3))
    return records
