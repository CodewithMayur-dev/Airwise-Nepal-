"""Documented AQI scales and the EPA NowCast algorithm.

Design rules that matter here:

1. A concentration and an AQI category are different things. Both are returned,
   and the concentration is always available even when the index is not.
2. Breakpoints are kept in data (not sprinkled through business logic) with the
   source stated, so a reader can find the documented definition.
3. NowCast never invents hours. Missing hours reduce coverage and, below the
   minimum hour count, the index is withheld with a reason.

Reference: US EPA "Technical Assistance Document for the Reporting of Daily Air
Quality" and the 2024 final PM NAAQS revision (PM2.5 breakpoint update).
"""

from __future__ import annotations

import math
from decimal import Decimal, ROUND_DOWN
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional, Sequence

# ---------------------------------------------------------------------------
# Categories (English + Nepali labels, colours for the interface layer only)
# ---------------------------------------------------------------------------

CATEGORY_EN = {
    1: "Good",
    2: "Moderate",
    3: "Unhealthy for Sensitive Groups",
    4: "Unhealthy",
    5: "Very Unhealthy",
    6: "Hazardous",
}

CATEGORY_NE = {
    1: "राम्रो",
    2: "मध्यम",
    3: "संवेदनशील समूहका लागि अस्वस्थ",
    4: "अस्वस्थ",
    5: "धेरै अस्वस्थ",
    6: "खतरनाक",
}

CATEGORY_COLOR = {
    1: "#00e400",
    2: "#ffff55",
    3: "#ff7b00",
    4: "#ff0000",
    5: "#8f3f97",
    6: "#7e0023",
}

CATEGORY_GUIDANCE_EN = {
    1: "Air quality is satisfactory and air pollution poses little or no risk.",
    2: "Acceptable air quality. Unusually sensitive people should consider limiting long outdoor exertion.",
    3: "Sensitive groups (children, older adults, people with heart or lung disease) should reduce long or intense outdoor activity.",
    4: "Everyone may begin to experience effects. Sensitive groups should avoid long outdoor exertion.",
    5: "Health alert. Avoid outdoor exertion; keep windows closed if indoor air allows.",
    6: "Health warning of emergency conditions. Stay indoors and follow local authority guidance.",
}

CATEGORY_GUIDANCE_NE = {
    1: "वायु गुणस्तर राम्रो छ, स्वास्थ्यका लागि खतरा कम छ।",
    2: "स्वीकार्य गुणस्तर। अति संवेदनशील व्यक्तिहरूले लामो समय बाहिर काम गर्दा ध्यान दिनुहोस्।",
    3: "संवेदनशील समूह (बालबालिका, बृद्धबृद्धा, हृदय/फोक्सो रोग भएकाहरू) ले बाहिरको कसरत घटाउनुहोस्।",
    4: "सबैलाई असर पर्न सक्छ। संवेदनशील समूहले बाहिर लामो समय काम गर्न जानु हुँदैन।",
    5: "स्वास्थ्य सतर्कता। बाहिर कसरत नगर्नुहोस्, सम्भव भए झ्याल बन्द राख्नुहोस्।",
    6: "आपतकालीन स्वास्थ्य चेतावनी। घरभित्र बस्नुहोस् र स्थानीय निकायका सुझाव मान्नुहोस्।",
}

SCALE_NAME = "US EPA AQI (2024 revision)"
SCALE_REFERENCE = "https://www.epa.gov/aqi"

# ---------------------------------------------------------------------------
# Breakpoints: (index_low, index_high, concentration_low, concentration_high)
# Concentration units are the ones in the ``unit`` column of the table below.
# ---------------------------------------------------------------------------

# PM2.5, 24-hour / NowCast, micrograms per cubic metre (2024 revision).
PM25_BREAKPOINTS: tuple[tuple[int, int, float, float], ...] = (
    (0, 50, 0.0, 9.0),
    (51, 100, 9.1, 35.4),
    (101, 150, 35.5, 55.4),
    (151, 200, 55.5, 125.4),
    (201, 300, 125.5, 225.4),
    (301, 500, 225.5, 425.4),
)

# PM10, 24-hour / NowCast, micrograms per cubic metre.
PM10_BREAKPOINTS: tuple[tuple[int, int, float, float], ...] = (
    (0, 50, 0, 54),
    (51, 100, 55, 154),
    (101, 150, 155, 254),
    (151, 200, 255, 354),
    (201, 300, 355, 424),
    (301, 400, 425, 504),
    (401, 500, 505, 604),
)

# Ozone, 8-hour running mean, parts per million.
O3_BREAKPOINTS: tuple[tuple[int, int, float, float], ...] = (
    (0, 50, 0.000, 0.054),
    (51, 100, 0.055, 0.070),
    (101, 150, 0.071, 0.085),
    (151, 200, 0.086, 0.105),
    (201, 300, 0.106, 0.200),
)

# Nitrogen dioxide, 1-hour, parts per billion.
NO2_BREAKPOINTS: tuple[tuple[int, int, float, float], ...] = (
    (0, 50, 0, 53),
    (51, 100, 54, 100),
    (101, 150, 101, 360),
    (151, 200, 361, 649),
    (201, 300, 650, 1249),
    (301, 400, 1250, 1649),
    (401, 500, 1650, 2049),
)

# Sulfur dioxide, 1-hour, parts per billion.
SO2_BREAKPOINTS: tuple[tuple[int, int, float, float], ...] = (
    (0, 50, 0, 35),
    (51, 100, 36, 75),
    (101, 150, 76, 185),
    (151, 200, 186, 304),
    (201, 300, 305, 604),
    (301, 400, 605, 804),
    (401, 500, 805, 1004),
)

# Carbon monoxide, 8-hour, parts per million.
CO_BREAKPOINTS: tuple[tuple[int, int, float, float], ...] = (
    (0, 50, 0.0, 4.4),
    (51, 100, 4.5, 9.4),
    (101, 150, 9.5, 12.4),
    (151, 200, 12.5, 15.4),
    (201, 300, 15.5, 30.4),
    (301, 400, 30.5, 40.4),
    (401, 500, 40.5, 50.4),
)

BREAKPOINTS: dict[str, tuple[tuple[int, int, float, float], ...]] = {
    "pm25": PM25_BREAKPOINTS,
    "pm10": PM10_BREAKPOINTS,
    "o3": O3_BREAKPOINTS,
    "no2": NO2_BREAKPOINTS,
    "so2": SO2_BREAKPOINTS,
    "co": CO_BREAKPOINTS,
}

# Unit expected by the breakpoint table for each pollutant.
BREAKPOINT_UNITS: dict[str, str] = {
    "pm25": "ug/m3",
    "pm10": "ug/m3",
    "o3": "ppm",
    "no2": "ppb",
    "so2": "ppb",
    "co": "ppm",
}

# Which averaging period each pollutant's index is defined on.
BASIS_PERIOD: dict[str, str] = {
    "pm25": "1h",  # NowCast over hourly values
    "pm10": "1h",
    "o3": "8h",
    "no2": "1h",
    "so2": "1h",
    "co": "8h",
}

POLLUTANT_LABEL: dict[str, str] = {
    "pm25": "PM2.5 (fine particles)",
    "pm10": "PM10 (coarse particles)",
    "o3": "Ozone (O3)",
    "no2": "Nitrogen dioxide (NO2)",
    "so2": "Sulfur dioxide (SO2)",
    "co": "Carbon monoxide (CO)",
}

POLLUTANT_LABEL_NE: dict[str, str] = {
    "pm25": "PM2.5 (सूक्ष्म धूलो)",
    "pm10": "PM10 (ठूलो धूलो)",
    "o3": "ओजोन (O3)",
    "no2": "नाइट्रोजन डाइअक्साइड (NO2)",
    "so2": "सल्फर डाइअक्साइड (SO2)",
    "co": "कार्बन मोनोअक्साइड (CO)",
}

VALID_POLLUTANTS = tuple(BREAKPOINTS.keys())


@dataclass(frozen=True)
class AqiResult:
    """Both halves of the answer: the concentration and the documented index."""

    pollutant: str
    concentration: Optional[float] = None
    unit: str = "ug/m3"
    aqi: Optional[int] = None
    category_id: Optional[int] = None
    basis: str = "nowcast"
    basis_hours: float = 0.0
    input_points: int = 0
    coverage_ratio: Optional[float] = None
    unavailable_reason: Optional[str] = None
    breakpoints_used: tuple[dict, ...] = field(default_factory=tuple)

    @property
    def category(self) -> Optional[str]:
        return CATEGORY_EN.get(self.category_id) if self.category_id else None

    @property
    def category_ne(self) -> Optional[str]:
        return CATEGORY_NE.get(self.category_id) if self.category_id else None

    @property
    def color(self) -> Optional[str]:
        return CATEGORY_COLOR.get(self.category_id) if self.category_id else None

    @property
    def guidance(self) -> Optional[str]:
        return CATEGORY_GUIDANCE_EN.get(self.category_id) if self.category_id else None

    @property
    def guidance_ne(self) -> Optional[str]:
        return CATEGORY_GUIDANCE_NE.get(self.category_id) if self.category_id else None


# ---------------------------------------------------------------------------
# Core maths
# ---------------------------------------------------------------------------


def category_from_aqi(aqi: int) -> int:
    if aqi <= 50:
        return 1
    if aqi <= 100:
        return 2
    if aqi <= 150:
        return 3
    if aqi <= 200:
        return 4
    if aqi <= 300:
        return 5
    return 6


def category_bounds(category_id: int) -> tuple[int, int]:
    """Inclusive AQI range for a category id."""
    ranges = {1: (0, 50), 2: (51, 100), 3: (101, 150), 4: (151, 200), 5: (201, 300), 6: (301, 500)}
    return ranges[category_id]


def aqi_from_concentration(pollutant: str, concentration: float) -> Optional[int]:
    """Linear interpolation inside the documented breakpoint table.

    Returns ``None`` for a negative or non-finite concentration rather than
    guessing an index.
    """
    if concentration is None:
        return None
    if not math.isfinite(concentration) or concentration < 0:
        return None
    table = BREAKPOINTS.get(pollutant)
    if not table:
        raise ValueError(f"No documented breakpoints for pollutant {pollutant!r}")

    # Truncate to the precision the scale is defined on (EPA convention).
    digits = 1 if pollutant in {"pm25", "o3", "co"} else 0
    if pollutant in {"o3"}:
        digits = 3
    truncated = float(Decimal(str(concentration)).quantize(
        Decimal(1).scaleb(-digits), rounding=ROUND_DOWN
    ))

    for index_low, index_high, conc_low, conc_high in table:
        if conc_low <= truncated <= conc_high:
            span = conc_high - conc_low
            if span <= 0:
                return int(index_high)
            return int(round(((index_high - index_low) / span) * (truncated - conc_low) + index_low))
    # Above the top breakpoint: report the maximum index, do not extrapolate.
    if truncated > table[-1][2]:
        return int(table[-1][1])
    return None


def concentration_from_aqi(pollutant: str, aqi: int) -> Optional[float]:
    table = BREAKPOINTS.get(pollutant)
    if not table:
        return None
    for index_low, index_high, conc_low, conc_high in table:
        if index_low <= aqi <= index_high:
            span = index_high - index_low
            if span <= 0:
                return conc_high
            return ((conc_high - conc_low) / span) * (aqi - index_low) + conc_low
    return None


def describe_breakpoints(pollutant: str) -> tuple[dict, ...]:
    return tuple(
        {
            "category": CATEGORY_EN[category_from_aqi(index_low)],
            "index_low": index_low,
            "index_high": index_high,
            "concentration_low": conc_low,
            "concentration_high": conc_high,
        }
        for index_low, index_high, conc_low, conc_high in BREAKPOINTS[pollutant]
    )


# ---------------------------------------------------------------------------
# NowCast (PM2.5 / PM10) — EPA algorithm
# ---------------------------------------------------------------------------


def nowcast_weights(values: Sequence[Optional[float]]) -> list[Optional[float]]:
    """EPA NowCast weights: weight falls as the most recent hour dominates.

    wc = 1 - (max - min) / max, truncated to a minimum of 0.5. Missing hours
    get weight 0 (they contribute nothing) and are excluded from the divisor.
    """
    present = [v for v in values if v is not None and math.isfinite(v) and v >= 0]
    if not present:
        return [None] * len(values)
    highest = max(present)
    lowest = min(present)
    if highest <= 0:
        wc = 1.0
    else:
        wc = max(0.5, 1.0 - (highest - lowest) / highest)
    weights: list[Optional[float]] = []
    for age, value in enumerate(values):
        if value is None or not math.isfinite(value) or value < 0:
            weights.append(None)
        else:
            weights.append(wc ** age)
    return weights


def nowcast(
    hourly: Sequence[Optional[float]],
    *,
    minimum_hours: int = 2,
    reference_time: Optional[datetime] = None,
) -> dict:
    """Compute the PM NowCast from up to 12 most-recent hourly averages.

    Returns the value plus the coverage actually used, or an explicit reason.
    """
    if not hourly:
        return {"value": None, "coverage": None, "hours_used": 0, "reason": "no_hourly_values"}

    window = list(hourly)[:12]
    total = len(window)
    present = [v for v in window if v is not None and math.isfinite(v) and v >= 0]

    # EPA: at least 2 of the most recent 3 hours must be present to report.
    first_three = [v for v in window[:3] if v is not None and math.isfinite(v) and v >= 0]
    if len(first_three) < min(2, minimum_hours):
        return {
            "value": None,
            "coverage": len(present) / total,
            "hours_used": 0,
            "reason": "insufficient_recent_hours",
        }

    if len(present) < minimum_hours:
        return {
            "value": None,
            "coverage": len(present) / total,
            "hours_used": len(present),
            "reason": "insufficient_coverage",
        }

    weights = nowcast_weights(window)
    numerator = sum(w * v for w, v in zip(weights, window) if w is not None and v is not None)
    denominator = sum(w for w in weights if w is not None)
    if denominator <= 0:
        return {"value": None, "coverage": len(present) / total, "hours_used": 0, "reason": "zero_weight"}

    value = round(numerator / denominator, 1)
    return {
        "value": value,
        "coverage": len(present) / total,
        "hours_used": len(present),
        "reason": None,
        "reference_time": reference_time,
    }


def rolling_mean(
    points: Iterable[tuple[datetime, Optional[float]]],
    hours: int,
    *,
    minimum_coverage: float = 0.75,
) -> list[dict]:
    """Trailing ``hours`` mean with explicit coverage, gaps never implied zero.

    ``points`` must be sorted descending by time (newest first).
    """
    ordered = sorted(points, key=lambda item: item[0], reverse=True)
    if not ordered:
        return []
    step = timedelta(hours=1)
    end = ordered[0][0]
    out: list[dict] = []
    # Walk forward from the oldest hour we can support.
    oldest = ordered[-1][0]
    current = end
    while current >= oldest:
        window = [v for t, v in ordered if current - step * (hours - 1) <= t <= current]
        present = [v for v in window if v is not None]
        coverage = len(present) / hours
        mean = None
        if coverage >= minimum_coverage:
            mean = round(sum(present) / len(present), 1)
        out.append(
            {
                "time_utc": current,
                "value": mean,
                "coverage": round(coverage, 3),
                "insufficient": mean is None,
            }
        )
        current = current - step
    return sorted(out, key=lambda item: item["time_utc"])


def latest_hour_floor(moment: Optional[datetime] = None) -> datetime:
    """Truncate to the top of the hour in UTC, the reporting anchor."""
    moment = moment or datetime.now(timezone.utc)
    moment = moment.astimezone(timezone.utc)
    return moment.replace(minute=0, second=0, microsecond=0)
