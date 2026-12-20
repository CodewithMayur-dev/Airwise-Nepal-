"""Normalisation: units, timestamps, duplicates and quality flags.

Source-specific shape stops at the adapter boundary. Everything downstream sees
one contract: UTC timestamps, one internal pollutant key, one canonical unit per
pollutant, and explicit flags for anything uncertain.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional

POLLUTANT_ALIASES = {
    "pm25": "pm25",
    "pm2_5": "pm25",
    "pm2.5": "pm25",
    "pm10": "pm10",
    "no2": "no2",
    "so2": "so2",
    "o3": "o3",
    "co": "co",
}

# Canonical unit per pollutant for storage and display.
CANONICAL_UNITS = {
    "pm25": "ug/m3",
    "pm10": "ug/m3",
    "no2": "ug/m3",
    "so2": "ug/m3",
    "o3": "ug/m3",
    "co": "ug/m3",
}

# Molecular weights used for ppb/ppm <-> ug/m3 at 25 C and 1013 hPa.
MOLAR_MASS = {"no2": 46.0055, "so2": 64.066, "o3": 48.00, "co": 28.010}

QUALITY_FLAG_DEFINITIONS = {
    "stale": "Observation older than the configured staleness window.",
    "negative_value": "Reported value below zero; rejected, not clamped.",
    "extreme_spike": "Value is far from the rolling median of its neighbours; review prompt only.",
    "unit_assumed": "Provider did not state a unit; canonical unit assumed and flagged.",
    "duplicate_removed": "Identical identity record collapsed during ingest.",
    "interpolated_gap": "Gap in the series; left empty, never filled.",
    "modeled": "Model estimate, not an instrument reading.",
    "synthetic": "Artificial demonstration data, not an observation.",
    "retrieval_delayed": "Provider responded slowly; retrieval time recorded.",
}

_UNIT_ALIASES = {
    "ug/m3": "ug/m3",
    "µg/m³": "ug/m3",
    "ugm3": "ug/m3",
    "μg/m3": "ug/m3",
    "ppb": "ppb",
    "ppm": "ppm",
}


def canonical_pollutant(raw: str) -> str:
    key = str(raw).strip().lower().replace(" ", "")
    if key not in POLLUTANT_ALIASES:
        raise ValueError(f"Unsupported pollutant {raw!r}")
    return POLLUTANT_ALIASES[key]


def canonical_unit(raw: Optional[str]) -> str:
    if raw is None or not str(raw).strip():
        return "ug/m3"
    key = str(raw).strip()
    return _UNIT_ALIASES.get(key, _UNIT_ALIASES.get(key.lower(), key))


def to_utc(moment: datetime | str) -> datetime:
    """Normalise any incoming timestamp to a timezone-aware UTC datetime."""
    if isinstance(moment, str):
        text = moment.strip().replace("Z", "+00:00")
        # Open-Meteo returns naive ISO strings with an offset parameter.
        parsed = datetime.fromisoformat(text)
    else:
        parsed = moment
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def convert_unit(value: float, unit: str, pollutant: str) -> tuple[float, str]:
    """Convert into the canonical unit for a pollutant.

    Mass-per-volume is kept as-is. Mixing-ratio units are converted at 25 C /
    1013 hPa and the conversion is always visible in the metadata layer.
    """
    unit_key = canonical_unit(unit)
    canonical = CANONICAL_UNITS.get(pollutant, "ug/m3")
    if value is None or not math.isfinite(value):
        return value, canonical
    if unit_key == canonical:
        return value, canonical

    mass = MOLAR_MASS.get(pollutant)
    if mass is None:
        raise ValueError(f"Cannot convert unit {unit_key!r} for pollutant {pollutant!r}")

    if unit_key == "ppb" and canonical == "ug/m3":
        return round(value * mass / 24.45, 2), canonical
    if unit_key == "ppm" and canonical == "ug/m3":
        return round(value * 1000 * mass / 24.45, 2), canonical
    if unit_key == "ug/m3" and canonical == "ppb":
        return round(value * 24.45 / mass, 2), canonical
    raise ValueError(f"Unsupported conversion {unit_key!r} -> {canonical!r}")


def quality_flags(
    *,
    value: Optional[float],
    observed_at_utc: datetime,
    retrieved_at_utc: datetime,
    stale_after_hours: float,
    neighbours: Optional[Iterable[float]] = None,
    data_kind: str = "measured",
    unit_stated: bool = True,
) -> list[str]:
    """Derive machine-readable flags. Flags are prompts, never silent fixes."""
    flags: list[str] = []
    if value is not None and (not math.isfinite(value) or value < 0):
        flags.append("negative_value")
    age = (retrieved_at_utc - observed_at_utc).total_seconds() / 3600.0
    if age > stale_after_hours:
        flags.append("stale")
    if not unit_stated:
        flags.append("unit_assumed")
    if data_kind == "modeled":
        flags.append("modeled")
    if data_kind == "synthetic":
        flags.append("synthetic")

    if value is not None and neighbours:
        window = [n for n in neighbours if n is not None and math.isfinite(n)]
        if window:
            window.sort()
            median = window[len(window) // 2]
            if median and median > 0 and abs(value - median) / median > 3.0:
                flags.append("extreme_spike")
    return flags


def flag_string(flags: list[str]) -> str:
    # Keep a stable, de-duplicated order for readability in the database.
    ordered = [f for f in QUALITY_FLAG_DEFINITIONS if f in flags]
    ordered += [f for f in flags if f not in ordered]
    return ",".join(ordered)[:255]


def dedupe(
    records: list[dict],
    keys=("station_key", "pollutant", "averaging_period", "observed_at_utc"),
) -> tuple[list[dict], int]:
    """Collapse identical identity records, reporting how many were removed."""
    seen: dict[tuple, dict] = {}
    removed = 0
    for record in records:
        identity = tuple(str(record.get(key)) for key in keys)
        if identity in seen:
            removed += 1
            continue
        seen[identity] = record
    return list(seen.values()), removed


def hour_series(
    start: datetime,
    end: datetime,
    step_hours: int = 1,
) -> list[datetime]:
    """Inclusive hourly grid used for coverage and gap detection."""
    start = to_utc(start)
    end = to_utc(end)
    step = timedelta(hours=step_hours)
    out: list[datetime] = []
    cursor = start
    while cursor <= end:
        out.append(cursor)
        cursor += step
    return out


GAP_PATTERN = re.compile(r"\s+")


def normalise_text(raw: Optional[str], limit: int = 255) -> str:
    if not raw:
        return ""
    collapsed = GAP_PATTERN.sub(" ", str(raw)).strip()
    return collapsed[:limit]
