"""AQI assembly: turns stored readings into a documented index + provenance."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from ..aqi import (
    BASIS_PERIOD,
    BREAKPOINT_UNITS,
    aqi_from_concentration,
    category_from_aqi,
    describe_breakpoints,
    nowcast,
)
from ..config import get_settings
from ..models import Reading, Station
from ..normalization import to_utc, utcnow
from . import coverage

HOUR = timedelta(hours=1)


def _provenance(reading: Reading, *, station: Station) -> dict:
    settings = get_settings()
    observed = to_utc(reading.observed_at_utc)
    retrieved = to_utc(reading.retrieved_at_utc)
    age = (retrieved - observed).total_seconds() / 3600.0
    age_now = (utcnow() - observed).total_seconds() / 3600.0
    source = reading.source
    flags = list(reading.flag_list)
    if age_now > settings.stale_after_hours and "stale" not in flags:
        flags.append("stale")
    return {
        "source_key": source.key,
        "source_name": source.name,
        "provider": source.provider,
        "attribution": source.attribution,
        "license_note": source.license_note,
        "data_kind": reading.data_kind,
        "unit": reading.unit,
        "averaging_period": reading.averaging_period,
        "observed_at_utc": observed,
        "retrieved_at_utc": retrieved,
        "age_hours": round(age_now, 2),
        "stale": age_now > settings.stale_after_hours,
        "timezone_label": f"{station.timezone} (NPT, UTC+05:45)",
        "quality_flags": flags,
        "unavailable_reason": None,
    }


def latest_for_station(
    session: Session,
    station: Station,
    pollutant: str,
) -> dict:
    """Latest index for one station/pollutant.

    PM pollutants use the EPA NowCast; gases use the mean of the period defined
    by the scale (1h for NO2/SO2, 8h for O3/CO). When the period cannot be built
    from the stored hours the concentration is still returned, with the index
    withheld and a reason.
    """
    settings = get_settings()
    rows = session.query(Reading).filter(
        Reading.station_id == station.id,
        Reading.pollutant == pollutant,
        Reading.observed_at_utc >= utcnow() - timedelta(hours=24),
    )
    readings = sorted(
        (row for row in rows if to_utc(row.observed_at_utc) <= utcnow()),
        key=lambda row: (to_utc(row.observed_at_utc), to_utc(row.retrieved_at_utc)),
        reverse=True,
    )
    if not readings:
        return {
            "station_key": station.key,
            "pollutant": pollutant,
            "value": None,
            "unit": BREAKPOINT_UNITS[pollutant],
            "aqi": None,
            "category": None,
            "category_ne": None,
            "color": None,
            "basis": "1h_mean",
            "basis_hours": 1.0,
            "input_points": 0,
            "coverage_ratio": None,
            "provenance": None,
            "unavailable_reason": "no_stored_readings_for_pollutant",
            "concentration_statement": "No approved data is available for this location and pollutant, so no value is shown.",
            "breakpoints_used": describe_breakpoints(pollutant),
        }

    newest = readings[0]
    signature = (newest.source_id, newest.data_kind, newest.unit, newest.averaging_period)
    readings = [row for row in readings if
                (row.source_id, row.data_kind, row.unit, row.averaging_period) == signature]
    provenance = _provenance(newest, station=station)

    # Group by hour anchor (newest retrieval wins) preserving missing hours.
    by_hour: dict[datetime, float] = {}
    for row in readings:
        if row.value is None:
            continue
        anchor = to_utc(row.observed_at_utc).replace(minute=0, second=0, microsecond=0)
        by_hour.setdefault(anchor, row.value)

    end = to_utc(newest.observed_at_utc).replace(minute=0, second=0, microsecond=0)
    basis_period = BASIS_PERIOD[pollutant]
    window_hours = 12 if basis_period == "1h" else 8
    times = [end - HOUR * i for i in range(window_hours)]
    hourly = [by_hour.get(moment) for moment in times]
    present = [v for v in hourly if v is not None]
    coverage_used = coverage.coverage_ratio(hourly)

    if pollutant in {"pm25", "pm10"} and newest.unit == "ug/m3" and newest.averaging_period == "1h":
        result = nowcast(hourly, minimum_hours=2, reference_time=end)
        value = result["value"]
        basis = "nowcast"
        basis_hours = float(result["hours_used"])
        reason = result.get("reason")
    elif pollutant in {"pm25", "pm10"}:
        value = None
        basis = "unavailable"
        basis_hours = 0.0
        reason = "incompatible_unit_or_period"
    else:
        # Stored gas concentrations use mass units. Gas AQI needs a separate
        # validated conversion and pollutant-specific reporting rules.
        value = None
        basis = "unavailable"
        basis_hours = 0.0
        reason = "gas_aqi_not_validated"
    index = aqi_from_concentration(pollutant, value) if value is not None else None
    statement = _statement(pollutant, value, index)

    return {
        "station_key": station.key,
        "pollutant": pollutant,
        "value": value,
        "unit": BREAKPOINT_UNITS[pollutant],
        "aqi": index,
        "category": _category_en(index),
        "category_ne": _category_ne(index),
        "color": _color(index),
        "basis": basis,
        "basis_hours": basis_hours,
        "input_points": len(present),
        "coverage_ratio": coverage_used,
        "provenance": provenance,
        "concentration_statement": statement,
        "unavailable_reason": reason,
        "breakpoints_used": describe_breakpoints(pollutant),
    }


def _statement(pollutant: str, value: Optional[float], index: Optional[int]) -> str:
    """Keep the concentration and the category visibly separate."""
    unit = BREAKPOINT_UNITS[pollutant]
    if value is None:
        return "A concentration could not be computed from the stored hours, so no index is reported."
    if index is None:
        return f"Measured concentration {value} {unit}. The index could not be computed from this value, so no category is shown."
    return (
        f"Concentration {value} {unit} converts to index {index} on the documented scale. "
        "The index is a calculation from the labeled source data."
    )


def _category_en(index: Optional[int]) -> Optional[str]:
    return _category(index, "en")


def _category_ne(index: Optional[int]) -> Optional[str]:
    return _category(index, "ne")


def _category(index: Optional[int], lang: str) -> Optional[str]:
    from ..aqi import CATEGORY_EN, CATEGORY_NE

    if index is None:
        return None
    return (CATEGORY_NE if lang == "ne" else CATEGORY_EN).get(category_from_aqi(index))


def _color(index: Optional[int]) -> Optional[str]:
    from ..aqi import CATEGORY_COLOR

    if index is None:
        return None
    return CATEGORY_COLOR.get(category_from_aqi(index))


def latest_overall(session: Session, station: Station) -> dict:
    """Pollutant with the highest index, used for the headline card."""
    per_pollutant = [latest_for_station(session, station, pollutant) for pollutant in ("pm25", "pm10", "no2", "so2", "o3", "co")]
    scored = [row for row in per_pollutant if row["aqi"] is not None]
    if not scored:
        return {
            "station_key": station.key,
            "pollutant": None,
            "aqi": None,
            "category": None,
            "reason": "no_index_for_any_pollutant",
            "per_pollutant": per_pollutant,
        }
    best = max(scored, key=lambda row: row["aqi"])
    best["per_pollutant"] = per_pollutant
    return best
