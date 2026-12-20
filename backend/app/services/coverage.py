"""Coverage, gap detection and comparison compatibility.

The interface must show missing intervals and refuse incompatible comparisons.
This module is the reason those rules are enforced rather than hoped for.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional, Sequence

from ..aqi import latest_hour_floor
from ..normalization import to_utc

TimeT = datetime


def hour_grid(start: TimeT, end: TimeT, step_hours: int = 1) -> list[TimeT]:
    """Inclusive hourly grid aligned to whole hours in UTC."""
    start = to_utc(start).replace(minute=0, second=0, microsecond=0)
    end = to_utc(end).replace(minute=0, second=0, microsecond=0)
    grid: list[TimeT] = []
    cursor = start
    while cursor <= end:
        grid.append(cursor)
        cursor += timedelta(hours=step_hours)
    return grid


def coverage_ratio(values: Sequence[Optional[float]]) -> float:
    if not values:
        return 0.0
    present = [v for v in values if v is not None]
    return round(len(present) / len(values), 3)


def find_gaps(
    grid: Sequence[TimeT],
    values: Sequence[Optional[float]],
    *,
    minimum_length: int = 2,
) -> list[dict]:
    """Return contiguous missing intervals with NPT-friendly local strings.

    A gap is reported as missing, never interpolated. Consecutive missing hours
    are grouped so a chart can break the line instead of drawing a cliff.
    """
    gaps: list[dict] = []
    run: list[TimeT] = []

    def flush() -> None:
        if len(run) >= minimum_length:
            gaps.append(
                {
                    "start_utc": run[0],
                    "end_utc": run[-1],
                    "hours": len(run),
                    "start_local": local_label(run[0]),
                    "end_local": local_label(run[-1]),
                }
            )
        run.clear()

    for moment, value in zip(grid, values):
        if value is None:
            run.append(moment)
        else:
            flush()
    flush()
    return gaps


def local_label(moment: TimeT) -> str:
    """Nepal local time label (NPT = UTC+05:45) without a tz database."""
    npt = to_utc(moment) + timedelta(hours=5, minutes=45)
    return npt.strftime("%Y-%m-%d %H:%M") + " NPT"


def series_alignment(
    left_hours: Iterable[Optional[float]],
    right_hours: Iterable[Optional[float]],
) -> dict:
    """Overlap and per-series coverage used to gate a side-by-side comparison."""
    left = list(left_hours)
    right = list(right_hours)
    overlap = sum(1 for a, b in zip(left, right) if a is not None and b is not None)
    return {
        "overlap_hours": overlap,
        "left_coverage": coverage_ratio(left),
        "right_coverage": coverage_ratio(right),
        "overlap_ratio": round(overlap / max(len(left), 1), 3),
    }


def common_window(
    rows: Sequence[dict],
    *,
    minimum_coverage: float = 0.5,
) -> dict:
    """Compute the window where every candidate series has usable data.

    ``rows`` items need ``times`` (list of datetimes) and ``values``.
    """
    usable = [row for row in rows if row.get("coverage_ratio", 0) >= minimum_coverage]
    if len(usable) != len(rows):
        return {
            "comparable": False,
            "first": None,
            "last": None,
            "excluded": [row["station_key"] for row in rows if row not in usable],
            "reason": "coverage_below_threshold",
        }
    firsts = [min(row["times"]) for row in usable if row["times"]]
    lasts = [max(row["times"]) for row in usable if row["times"]]
    if not firsts or not lasts:
        return {"comparable": False, "first": None, "last": None, "excluded": [], "reason": "no_data"}
    first, last = max(firsts), min(lasts)
    if first >= last:
        return {"comparable": False, "first": first, "last": last, "excluded": [], "reason": "no_overlapping_window"}
    return {"comparable": True, "first": first, "last": last, "excluded": [], "reason": None}


def compatibility(
    signatures: Sequence[dict],
) -> tuple[bool, str]:
    """Can these series be shown side by side?

    Series are only comparable when they share source, data kind and averaging
    period. Observations and model output are never merged, and an observation
    is never compared to a forecast as if both were measurements.
    """
    if not signatures:
        return False, "No series available to compare."
    unique = {json_signature(sig) for sig in signatures}
    if len(unique) == 1:
        kinds = {sig.get("data_kind") for sig in signatures}
        if kinds == {"modeled"}:
            return True, "All series are model estimates from the same source. Treat as one model layer, not measurements."
        return True, "All series share source, data kind and averaging period, so they can be compared."
    kinds = {sig.get("data_kind") for sig in signatures}
    if "measured" in kinds and "modeled" in kinds:
        return (
            False,
            "Comparison refused: measured observations and model estimates are different data kinds. "
            "They are shown separately so an estimate cannot look like a reading.",
        )
    return (
        False,
        "Comparison refused: series differ in source, data kind or averaging period. "
        "Only compatible periods and sources are plotted together.",
    )


def json_signature(series_meta: dict) -> str:
    return "|".join(
        [
            str(series_meta.get("source_key", "")),
            str(series_meta.get("data_kind", "")),
            str(series_meta.get("averaging_period", "")),
            str(series_meta.get("unit", "")),
        ]
    )


def reporting_window(hours: int) -> tuple[TimeT, TimeT]:
    """Recent window ending at the last whole hour."""
    end = latest_hour_floor(datetime.now(timezone.utc))
    return end - timedelta(hours=hours), end
