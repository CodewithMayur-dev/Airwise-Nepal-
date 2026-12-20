"""/aqi endpoints: the latest index for one site and gated comparisons."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..aqi import BREAKPOINT_UNITS, VALID_POLLUTANTS
from ..config import get_settings
from ..db import get_db
from ..schemas import AqiOut, AqiBreakpointOut, CompareOut, CompareRow, Provenance
from ..services import aqi_service, coverage, repository
from ..normalization import to_utc

router = APIRouter(prefix="/aqi", tags=["aqi"])

TIMEZONE_LABEL = "Asia/Kathmandu (NPT, UTC+05:45)"


@router.get("/latest", response_model=AqiOut)
def latest(
    station: str = Query(..., description="Station key"),
    pollutant: str = Query("pm25", description="pm25, pm10, no2, so2, o3 or co"),
    db: Session = Depends(get_db),
) -> AqiOut:
    if pollutant not in VALID_POLLUTANTS:
        raise HTTPException(status_code=400, detail=f"Unsupported pollutant {pollutant!r}")
    station_row = repository.get_station(db, station)
    if not station_row:
        raise HTTPException(status_code=404, detail=f"Unknown station key {station!r}")

    result = aqi_service.latest_for_station(db, station_row, pollutant)
    breakpoints = [AqiBreakpointOut(**item) for item in result.pop("breakpoints_used", [])]
    provenance = result.pop("provenance", None)
    statement = result.pop("concentration_statement", "")

    return AqiOut(
        station_key=station,
        pollutant=pollutant,
        unit=BREAKPOINT_UNITS[pollutant],
        scale_reference=result.pop("scale_reference", None) or "https://www.epa.gov/aqi",
        provenance=Provenance(**provenance) if provenance else None,
        concentration_statement=statement,
        basis=result.get("basis", "1h_mean"),
        basis_hours=result.get("basis_hours", 1.0),
        input_points=result.get("input_points", 0),
        coverage_ratio=result.get("coverage_ratio"),
        unavailable_reason=result.get("unavailable_reason"),
        scale=result.pop("scale", "US EPA AQI (2024 revision)"),
        breakpoints_used=breakpoints,
        value=result.get("value"),
        aqi=result.get("aqi"),
        category=result.get("category"),
        category_ne=result.get("category_ne"),
        color=result.get("color"),
    )


@router.get("/compare", response_model=CompareOut)
def compare(
    stations: str = Query(..., description="Comma separated station keys (2-6)"),
    pollutant: str = Query("pm25"),
    hours: int = Query(72, ge=6, le=720),
    db: Session = Depends(get_db),
) -> CompareOut:
    if pollutant not in VALID_POLLUTANTS:
        raise HTTPException(status_code=400, detail=f"Unsupported pollutant {pollutant!r}")
    keys = [key.strip() for key in stations.split(",") if key.strip()]
    if len(keys) < 2:
        raise HTTPException(status_code=400, detail="Provide at least two station keys to compare.")
    keys = keys[:6]

    settings = get_settings()
    rows: list[CompareRow] = []
    signatures: list[dict] = []
    series_meta: list[dict] = []

    for key in keys:
        station_row = repository.get_station(db, key)
        if not station_row:
            raise HTTPException(status_code=404, detail=f"Unknown station key {key!r}")
        readings = repository.series(db, station_row, pollutant, hours=hours)
        if not readings:
            rows.append(
                CompareRow(
                    station_key=key,
                    station_name=station_row.name,
                    source_key="none",
                    data_kind="measured",
                    unit=BREAKPOINT_UNITS[pollutant],
                    coverage_ratio=0.0,
                    excluded_reason="no_stored_readings_in_window",
                )
            )
            continue

        by_hour: dict = {}
        for row in readings:
            if row.value is None:
                continue
            anchor = to_utc(row.observed_at_utc).replace(minute=0, second=0, microsecond=0)
            by_hour.setdefault(anchor, row.value)
        times = sorted(by_hour)
        values = [by_hour[time] for time in times]
        ratio = round(len(times) / max(hours, 1), 3)
        signature = {
            "source_key": readings[0].source.key,
            "data_kind": readings[0].data_kind,
            "averaging_period": readings[0].averaging_period,
            "unit": readings[0].unit,
        }
        signatures.append(signature)
        series_meta.append(
            {
                "station_key": key,
                "times": times,
                "values": values,
                "coverage_ratio": ratio,
            }
        )
        latest_index = aqi_service.latest_for_station(db, station_row, pollutant)
        rows.append(
            CompareRow(
                station_key=key,
                station_name=station_row.name,
                source_key=readings[0].source.key,
                data_kind=readings[0].data_kind,
                unit=readings[0].unit,
                coverage_ratio=ratio,
                aqi=latest_index.get("aqi"),
                concentration=latest_index.get("value"),
                category=latest_index.get("category"),
            )
        )

    comparable, note = coverage.compatibility(signatures)
    window = coverage.common_window(series_meta, minimum_coverage=0.5) if comparable else {
        "comparable": False,
        "first": None,
        "last": None,
        "excluded": [row.station_key for row in rows if row.excluded_reason],
        "reason": "incompatible_series",
    }

    for row in rows:
        if row.excluded_reason:
            continue
        if not comparable:
            row.excluded_reason = "incompatible_series"
            continue
        if row.coverage_ratio < 0.5:
            row.excluded_reason = "coverage_below_threshold"
        else:
            row.first_common_time_utc = window.get("first")
            row.last_common_time_utc = window.get("last")

    return CompareOut(
        pollutant=pollutant,
        unit=BREAKPOINT_UNITS[pollutant],
        averaging_period="1h",
        comparable=comparable,
        compatibility_note=note,
        window_hours=min(hours, settings.snapshot_max_hours),
        rows=rows,
    )


@router.get("/breakpoints")
def breakpoints(pollutant: str = Query("pm25")) -> dict:
    """Publish the documented scale so a reader can locate its definition."""
    if pollutant not in VALID_POLLUTANTS:
        raise HTTPException(status_code=400, detail=f"Unsupported pollutant {pollutant!r}")
    return {
        "pollutant": pollutant,
        "scale": "US EPA AQI (2024 revision)",
        "reference": "https://www.epa.gov/aqi",
        "unit": BREAKPOINT_UNITS[pollutant],
        "breakpoints": [
            {
                "category": item["category"],
                "index_low": item["index_low"],
                "index_high": item["index_high"],
                "concentration_low": item["concentration_low"],
                "concentration_high": item["concentration_high"],
            }
            for item in aqi_service.describe_breakpoints(pollutant)
        ],
    }
