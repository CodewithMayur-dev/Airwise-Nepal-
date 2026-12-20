"""Open-Meteo Air Quality adapter — clearly labelled MODEL layer.

This returns ``data_kind="modeled"`` with ``model_name`` and ``forecast_issue_at``
filled in. Model output is never merged into an observation series: the API
exposes them as separate series and the comparison layer refuses to mix them,
because grid resolution cannot support neighbourhood precision.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Optional

import httpx

from ..config import get_settings
from ..normalization import canonical_pollutant, canonical_unit, convert_unit, to_utc

logger = logging.getLogger("airwise.adapters.open_meteo")

# Internal key -> Open-Meteo hourly variable
VARIABLES = {"pm25": "pm2_5", "pm10": "pm10", "no2": "nitrogen_dioxide", "so2": "sulphur_dioxide", "o3": "ozone", "co": "carbon_monoxide"}

MODEL_NAME = "Open-Meteo CAMS global air quality (model)"


class AdapterUnavailable(RuntimeError):
    """Raised when the model layer cannot answer."""


def _request(params: dict) -> dict:
    settings = get_settings()
    url = settings.open_meteo_base_url
    attempts = max(1, settings.max_retries + 1)
    last_error: Optional[str] = None

    for attempt in range(attempts):
        try:
            with httpx.Client(timeout=settings.fetch_timeout_seconds) as client:
                response = client.get(url, params=params)
            if response.status_code in (429, 500, 502, 503, 504):
                last_error = f"provider returned HTTP {response.status_code}"
                time.sleep(min(2**attempt, 4))
                continue
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            last_error = f"transport error: {exc.__class__.__name__}"
            time.sleep(min(2**attempt, 4))
        except ValueError as exc:
            last_error = f"bad payload: {exc}"
            break
    raise AdapterUnavailable(f"Open-Meteo unavailable after {attempts} attempt(s): {last_error}")


def modeled_records(
    latitude: float,
    longitude: float,
    *,
    station_key: str,
    pollutants: tuple[str, ...] = ("pm25", "pm10"),
    past_days: int = 7,
    forecast_days: int = 2,
    source_key: str = "open_meteo",
) -> list[dict]:
    """Hourly model values for one grid point, including the forecast tail."""
    settings = get_settings()
    variables = [VARIABLES[p] for p in pollutants if p in VARIABLES]
    if not variables:
        return []

    payload = _request(
        {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": ",".join(variables),
            "past_days": min(past_days, settings.snapshot_max_hours // 24),
            "forecast_days": forecast_days,
            "timezone": "UTC",
            "domains": "cams_global",
        }
    )

    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    retrieved_at = datetime.now(timezone.utc)
    records: list[dict] = []

    for index, raw_time in enumerate(times):
        for pollutant in pollutants:
            variable = VARIABLES.get(pollutant)
            if not variable:
                continue
            series = hourly.get(variable) or []
            if index >= len(series):
                continue
            value = series[index]
            if value is None:
                records.append(
                    {
                        "station_key": station_key,
                        "pollutant": pollutant,
                        "value": None,
                        "unit": canonical_unit("ug/m3"),
                        "averaging_period": "1h",
                        "data_kind": "modeled",
                        "observed_at_utc": to_utc(raw_time),
                        "retrieved_at_utc": retrieved_at,
                        "model_name": MODEL_NAME,
                        "forecast_issue_at_utc": retrieved_at,
                        "source_key": source_key,
                        "original_ref": f"open-meteo:{latitude:.4f},{longitude:.4f}:{variable}",
                    }
                )
                continue
            try:
                canonical_pollutant(pollutant)
                converted, canonical = convert_unit(float(value), "ug/m3", pollutant)
            except ValueError:
                continue
            records.append(
                {
                    "station_key": station_key,
                    "pollutant": pollutant,
                    "value": converted,
                    "unit": canonical,
                    "averaging_period": "1h",
                    "data_kind": "modeled",
                    "observed_at_utc": to_utc(raw_time),
                    "retrieved_at_utc": retrieved_at,
                    "model_name": MODEL_NAME,
                    "forecast_issue_at_utc": retrieved_at,
                    "source_key": source_key,
                    "original_ref": f"open-meteo:{latitude:.4f},{longitude:.4f}:{variable}",
                }
            )
    return records
