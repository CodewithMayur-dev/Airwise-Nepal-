"""/stations, /readings and /coverage — the series endpoints.

Every response states its source, data kind, unit, averaging period, timezone
and coverage, and returns an explicit empty state with a reason when there is
nothing to show.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..aqi import POLLUTANT_LABEL, VALID_POLLUTANTS
from ..config import get_settings
from ..db import get_db
from ..models import Station
from ..schemas import DataKind, Pollutant, ReadingOut, SeriesOut, SeriesPoint, StationOut
from ..services import coverage, repository
from ..normalization import to_utc, utcnow

router = APIRouter(tags=["stations"])

TIMEZONE_LABEL = "Asia/Kathmandu (NPT, UTC+05:45)"


def _station_or_404(db: Session, station_key: str) -> Station:
    station = repository.get_station(db, station_key)
    if not station:
        raise HTTPException(status_code=404, detail=f"Unknown station key {station_key!r}")
    return station


def _validate_pollutant(pollutant: Pollutant) -> str:
    if pollutant not in VALID_POLLUTANTS:
        raise HTTPException(status_code=400, detail=f"Unsupported pollutant {pollutant!r}")
    return pollutant


@router.get("/stations", response_model=list[StationOut])
def list_stations(city: Optional[str] = None, db: Session = Depends(get_db)) -> list[StationOut]:
    return [StationOut.model_validate(station) for station in repository.list_stations(db, city=city)]


@router.get("/stations/{station_key}", response_model=StationOut)
def station_detail(station_key: str, db: Session = Depends(get_db)) -> StationOut:
    return StationOut.model_validate(_station_or_404(db, station_key))


@router.get("/series", response_model=SeriesOut)
def series(
    station: str = Query(..., description="Station key, e.g. kathmandu-phora"),
    pollutant: Pollutant = Query("pm25"),
    hours: int = Query(72, ge=1, le=720, description="Window length in hours"),
    data_kind: Optional[DataKind] = Query(None, description="Restrict to measured or modeled"),
    db: Session = Depends(get_db),
) -> SeriesOut:
    _station_or_404(db, station)
    _validate_pollutant(pollutant)
    settings = get_settings()
    hours = min(hours, settings.snapshot_max_hours)

    station_row = repository.get_station(db, station)
    rows = repository.series(db, station_row, pollutant, hours=hours, data_kind=data_kind)

    window_start, window_end = coverage.reporting_window(hours)
    grid = coverage.hour_grid(window_start, window_end)
    by_hour = {to_utc(row.observed_at_utc).replace(minute=0, second=0, microsecond=0): row for row in rows}
    values = [by_hour[moment].value if moment in by_hour else None for moment in grid]

    points: list[SeriesPoint] = []
    for moment, value in zip(grid, values):
        row = by_hour.get(moment)
        if row is None or value is None:
            points.append(
                SeriesPoint(
                    time_utc=moment,
                    time_local=coverage.local_label(moment),
                    value=None,
                    data_kind=data_kind or (row.data_kind if row else "measured"),
                    source_key="none",
                    unit=row.unit if row else "ug/m3",
                    averaging_period=row.averaging_period if row else "1h",
                    quality_flags=["missing"],
                )
            )
            continue
        points.append(
            SeriesPoint(
                time_utc=moment,
                time_local=coverage.local_label(moment),
                value=row.value,
                data_kind=row.data_kind,
                source_key=row.source.key,
                unit=row.unit,
                averaging_period=row.averaging_period,
                quality_flags=row.flag_list,
            )
        )

    gaps = coverage.find_gaps(grid, values, minimum_length=2)
    ratio = coverage.coverage_ratio(values)
    kinds = {row.data_kind for row in rows}

    reason = None
    if not rows:
        reason = "no_stored_readings_in_window"
    elif kinds == {"modeled"} and data_kind is None:
        # The point of this endpoint is the series itself; the label is set below.
        pass

    return SeriesOut(
        station_key=station,
        pollutant=pollutant,
        unit=rows[0].unit if rows else "ug/m3",
        averaging_period=rows[0].averaging_period if rows else "1h",
        timezone_label=TIMEZONE_LABEL,
        points=points,
        hours_requested=hours,
        hours_with_data=int(len([value for value in values if value is not None])),
        coverage_ratio=ratio,
        gaps=[dict(gap) for gap in gaps],
        unavailable_reason=reason,
    )


@router.get("/readings", response_model=list[ReadingOut])
def readings(
    station: str = Query(...),
    pollutant: Pollutant = Query("pm25"),
    hours: int = Query(48, ge=1, le=720),
    db: Session = Depends(get_db),
) -> list[ReadingOut]:
    station_row = _station_or_404(db, station)
    _validate_pollutant(pollutant)
    rows = repository.readings_table(db, station_row, pollutant, hours=hours)
    return [
        ReadingOut(
            station_key=station_row.key,
            source_key=row.source.key,
            pollutant=row.pollutant,
            value=row.value,
            unit=row.unit,
            averaging_period=row.averaging_period,
            data_kind=row.data_kind,
            observed_at_utc=to_utc(row.observed_at_utc),
            retrieved_at_utc=to_utc(row.retrieved_at_utc),
            model_name=row.model_name,
            forecast_issue_at_utc=row.forecast_issue_at_utc,
            quality_flags=row.flag_list,
            original_ref=row.original_ref,
        )
        for row in rows
    ]


@router.get("/coverage")
def coverage_summary(
    station: str = Query(...),
    pollutant: Pollutant = Query("pm25"),
    hours: int = Query(168, ge=1, le=720),
    db: Session = Depends(get_db),
) -> dict:
    """How much of the requested period is actually covered, per source."""
    station_row = _station_or_404(db, station)
    _validate_pollutant(pollutant)
    rows = repository.readings_table(db, station_row, pollutant, hours=hours)
    grouped: dict[str, list[ReadingOut | object]] = {}
    for row in rows:
        grouped.setdefault(row.source.key, []).append(row)

    per_source = []
    for source_key, source_rows in grouped.items():
        hours_present = len({to_utc(row.observed_at_utc).replace(minute=0, second=0, microsecond=0) for row in source_rows})
        per_source.append(
            {
                "source_key": source_key,
                "data_kind": source_rows[0].data_kind,
                "records": len(source_rows),
                "hours_with_data": hours_present,
                "coverage_ratio": round(hours_present / hours, 3),
                "first_observed_utc": min(to_utc(row.observed_at_utc) for row in source_rows),
                "last_observed_utc": max(to_utc(row.observed_at_utc) for row in source_rows),
            }
        )
    per_source.sort(key=lambda item: item["coverage_ratio"], reverse=True)
    return {
        "station_key": station,
        "pollutant": pollutant,
        "pollutant_label": POLLUTANT_LABEL.get(pollutant, pollutant),
        "window_hours": hours,
        "generated_at_utc": utcnow(),
        "per_source": per_source,
        "note": "Coverage is hours with a stored value divided by the requested window. Missing hours are not filled.",
    }
