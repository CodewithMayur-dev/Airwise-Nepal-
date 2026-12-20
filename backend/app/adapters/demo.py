"""Offline demo adapter — deterministic Nepal dataset for development.

Purpose: let the whole stack be exercised (charts, gaps, staleness, comparisons,
explanations) with no API key and no network. The generated records carry the
same provenance contract as real adapters and are clearly marked
``source_key="demo-seed"`` with ``original_ref`` pointing at the generator, so a
reader can always tell demo values from measurements.

Nothing here is used for a claim about real air quality in Nepal.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Optional

from ..normalization import to_utc

SOURCE_KEY = "demo-seed"
SOURCE_NAME = "AIRWISE demo dataset (synthetic)"
MODEL_SOURCE_KEY = "demo-model"
MODEL_SOURCE_NAME = "AIRWISE demo model layer (synthetic)"

# Hand-maintained catalogue of supported demo locations.
STATIONS: tuple[dict, ...] = (
    {
        "key": "kathmandu-phora",
        "name": "Phora Durbar, Kathmandu",
        "city": "Kathmandu",
        "province": "Bagmati",
        "latitude": 27.6961,
        "longitude": 85.3128,
        "elevation_m": 1330,
        "note": "Basin core site; strong winter inversion and morning traffic peak in the demo series.",
    },
    {
        "key": "lalitpur-pulchowk",
        "name": "Pulchowk, Lalitpur",
        "city": "Lalitpur",
        "province": "Bagmati",
        "latitude": 27.6785,
        "longitude": 85.3167,
        "elevation_m": 1350,
        "note": "Roadside corridor site; demo shows dusty daytime hour spikes.",
    },
    {
        "key": "bhaktapur-suryabinayak",
        "name": "Suryabinayak, Bhaktapur",
        "city": "Bhaktapur",
        "province": "Bagmati",
        "latitude": 27.6728,
        "longitude": 85.4353,
        "elevation_m": 1400,
        "note": "Brick-kiln influence represented by an evening PM10 bump in the demo series.",
    },
    {
        "key": "pokhara-lakeside",
        "name": "Lakeside, Pokhara",
        "city": "Pokhara",
        "province": "Gandaki",
        "latitude": 28.2096,
        "longitude": 83.9756,
        "elevation_m": 822,
        "note": "Lower basin background; demo includes a deliberately broken reporting period.",
    },
    {
        "key": "biratnagar-rani",
        "name": "Rani, Biratnagar",
        "city": "Biratnagar",
        "province": "Koshi",
        "latitude": 26.4525,
        "longitude": 87.2718,
        "elevation_m": 75,
        "note": "Terai industrial corridor; highest demo winter background.",
    },
    {
        "key": "butwal-town",
        "name": "Town, Butwal",
        "city": "Butwal",
        "province": "Lumbini",
        "latitude": 27.7006,
        "longitude": 83.4484,
        "elevation_m": 220,
        "note": "Highway corridor; demo shows a persistent afternoon rise.",
    },
    {
        "key": "bharatpur-narayanghat",
        "name": "Narayanghat, Bharatpur",
        "city": "Bharatpur",
        "province": "Bagmati",
        "latitude": 27.6840,
        "longitude": 84.4300,
        "elevation_m": 205,
        "note": "River-valley junction; demo includes monsoon-season low coverage.",
    },
    {
        "key": "dhangadhi-geta",
        "name": "Geta, Dhangadhi",
        "city": "Dhangadhi",
        "province": "Sudurpashchim",
        "latitude": 28.6983,
        "longitude": 80.5908,
        "elevation_m": 180,
        "note": "Far-west site; demo model layer is the only available series here.",
    },
)

# One row per station: baseline PM2.5, diurnal amplitude and traffic peak hour.
PROFILE = {
    "kathmandu-phora": dict(base=62.0, amplitude=26.0, peak=9.0, noise=0.14),
    "lalitpur-pulchowk": dict(base=70.0, amplitude=31.0, peak=10.0, noise=0.16),
    "bhaktapur-suryabinayak": dict(base=58.0, amplitude=22.0, peak=19.0, noise=0.15),
    "pokhara-lakeside": dict(base=33.0, amplitude=14.0, peak=8.0, noise=0.18),
    "biratnagar-rani": dict(base=88.0, amplitude=30.0, peak=7.0, noise=0.13),
    "butwal-town": dict(base=74.0, amplitude=24.0, peak=13.0, noise=0.14),
    "bharatpur-narayanghat": dict(base=54.0, amplitude=18.0, peak=11.0, noise=0.17),
    "dhangadhi-geta": dict(base=41.0, amplitude=16.0, peak=9.0, noise=0.19),
}

# Deliberate data problems so the interface has real empty states to explain.
GAP_WINDOWS: dict[str, tuple[str, str]] = {
    # Station key -> (start hour offset, length in hours)
    "pokhara-lakeside": (48, 17),
    "bharatpur-narayanghat": (96, 40),
}

STALE_STATIONS = {"biratnagar-rani"}  # last observation lags the others
MODELED_ONLY_STATIONS = {"dhangadhi-geta"}  # no instrument series in the demo


def _pm_ratio_for(hour_local: int) -> float:
    """Coarse/fine ratio varies with dust-dominated hours (traffic, kilns)."""
    if 7 <= hour_local <= 11 or 17 <= hour_local <= 21:
        return 1.25
    return 1.05


def _seeded(index: int) -> float:
    """Cheap deterministic pseudo-noise in [-1, 1]."""
    value = math.sin(index * 12.9898) * 43758.5453
    return (value - math.floor(value)) * 2.0 - 1.0


def generate_hourly_records(
    *,
    hours: int = 336,
    end: Optional[datetime] = None,
    pollutants: tuple[str, ...] = ("pm25", "pm10"),
) -> list[dict]:
    """Build the demo dataset: hourly PM2.5/PM10 for every station."""
    end = to_utc(end or datetime.now(timezone.utc)).replace(minute=0, second=0, microsecond=0)
    retrieved_at = datetime.now(timezone.utc)
    records: list[dict] = []

    for station in STATIONS:
        key = station["key"]
        profile = PROFILE[key]
        stale = key in STALE_STATIONS
        modeled_only = key in MODELED_ONLY_STATIONS
        gap_start, gap_length = GAP_WINDOWS.get(key, (-1, 0))

        for offset in range(hours, 0, -1):
            moment = end - timedelta(hours=offset - 1)
            hour_index = int(moment.timestamp() // 3600)
            local_hour = (moment.hour + 5) % 24  # NPT is UTC+05:45 (rounded for the demo)
            if local_hour >= 6:
                local_hour -= 5
            else:
                local_hour += 19

            if gap_start <= offset < gap_start + gap_length:
                continue

            diurnal = math.cos(((local_hour - profile["peak"]) % 24) / 24 * 2 * math.pi)
            seasonal = 1.0 + 0.35 * math.sin(hour_index / (24 * 30))
            weekly = 1.12 if moment.weekday() < 5 else 0.92
            noise = 1.0 + _seeded(hour_index + len(key)) * profile["noise"]
            pm25 = profile["base"] + profile["amplitude"] * max(diurnal, 0.0)
            pm25 = max(2.0, pm25 * seasonal * weekly * noise)

            ratio = _pm_ratio_for(local_hour)
            pm10 = max(3.0, pm25 * ratio + (12.0 if key == "bhaktapur-suryabinayak" else 6.0))

            if stale and offset > 26:
                continue  # simulate a monitor that stopped reporting

            for pollutant, value in (("pm25", pm25), ("pm10", pm10)):
                if pollutant not in pollutants:
                    continue
                records.append(
                    {
                        "station_key": key,
                        "pollutant": pollutant,
                        "value": round(value, 1),
                        "unit": "ug/m3",
                        "averaging_period": "1h",
                        "data_kind": "synthetic",
                        "observed_at_utc": moment,
                        "retrieved_at_utc": retrieved_at - timedelta(hours=offset) if stale else retrieved_at,
                        "model_name": MODEL_SOURCE_NAME if modeled_only else None,
                        "forecast_issue_at_utc": retrieved_at if modeled_only else None,
                        "source_key": MODEL_SOURCE_KEY if modeled_only else SOURCE_KEY,
                        "original_ref": f"demo-generator:{key}:{pollutant}",
                        "unit_stated": True,
                    }
                )
    return records


def generate_forecast_records(
    *,
    station_key: str,
    latitude: float,
    longitude: float,
    horizon_hours: int = 48,
) -> list[dict]:
    """Naive persistence-with-diurnal-shape forecast, always labelled modeled."""
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    retrieved_at = end
    profile = PROFILE.get(station_key) or PROFILE["kathmandu-phora"]
    records: list[dict] = []

    for offset in range(1, horizon_hours + 1):
        moment = end + timedelta(hours=offset)
        local_hour = (moment.hour + 5) % 24
        diurnal = math.cos(((local_hour - profile["peak"]) % 24) / 24 * 2 * math.pi)
        decay = 0.98 ** offset
        pm25 = max(2.0, (profile["base"] + profile["amplitude"] * max(diurnal, 0.0)) * decay)
        pm10 = max(3.0, pm25 * _pm_ratio_for(local_hour))
        for pollutant, value in (("pm25", pm25), ("pm10", pm10)):
            records.append(
                {
                    "station_key": station_key,
                    "pollutant": pollutant,
                    "value": round(value, 1),
                    "unit": "ug/m3",
                    "averaging_period": "1h",
                    "data_kind": "synthetic",
                    "observed_at_utc": moment,
                    "retrieved_at_utc": retrieved_at,
                    "model_name": "AIRWISE persistence demo forecast",
                    "forecast_issue_at_utc": retrieved_at,
                    "source_key": MODEL_SOURCE_KEY,
                    "original_ref": f"demo-forecast:{station_key}:{latitude:.2f},{longitude:.2f}",
                }
            )
    return records
