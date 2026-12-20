"""Ingest orchestration.

Each run: record an audit row, fetch from the adapter with bounded retries,
normalise, dedupe, write, then report how much actually landed. A provider
failing is a normal outcome, not an exception to swallow.
"""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy.orm import Session

from ..adapters import demo, open_meteo, openaq
from ..adapters.openaq import AdapterUnavailable as OpenAQUnavailable
from ..config import get_settings
from ..models import Station
from ..normalization import dedupe
from . import repository

logger = logging.getLogger("airwise.ingest")


def ingest_demo(session: Session, *, hours: int = 336, force: bool = False) -> dict:
    """Load (or reload) the offline demo dataset."""
    repository.init_db_and_seed(session, force=force, include_demo=True)
    stats = repository.upsert_readings(session, demo.generate_hourly_records(hours=hours))
    session.commit()
    return {"source": demo.SOURCE_KEY, "status": "ok", **stats}


def ingest_openaq(session: Session, *, city: Optional[str] = None, hours: int = 72) -> dict:
    """Pull observations for every active station that has a provider id."""
    settings = get_settings()
    if not settings.openaq_enabled:
        repository.record_ingest_run(
            session,
            source_key="openaq",
            kind="observations",
            status="skipped",
            records_written=0,
            message="OPENAQ_API_KEY not configured; no observations were fetched or assumed.",
        )
        session.commit()
        return {"source": "openaq", "status": "skipped", "reason": "OPENAQ_API_KEY not configured", "inserted": 0}

    stations = repository.list_stations(session, city=city)
    stations = [station for station in stations if station.provider_station_id]
    inserted = 0
    failures: list[dict] = []

    for station in stations:
        try:
            sensors = openaq.location_sensors(station.provider_station_id)
            by_parameter = {}
            for sensor in sensors:
                name = (sensor.get("parameter") or {}).get("name")
                if name:
                    by_parameter.setdefault(name, []).append(sensor)
            records = []
            for name, candidates in by_parameter.items():
                if len(candidates) != 1:
                    failures.append({"station_key": station.key,
                                     "reason": f"Multiple {name} sensors require explicit selection"})
                    continue
                records.extend(openaq.recent_history_records(
                    station.key, station.provider_station_id,
                    sensors_id=int(candidates[0]["id"]), hours=hours,
                ))
            records, removed = dedupe(records)
            stats = repository.upsert_readings(session, records)
            inserted += stats["inserted"]
        except OpenAQUnavailable as exc:
            failures.append({"station_key": station.key, "reason": str(exc)})
            logger.warning("OpenAQ unavailable for %s: %s", station.key, exc)

    status = "ok" if not failures else "partial"
    repository.record_ingest_run(
        session,
        source_key="openaq",
        kind="observations",
        status=status,
        records_written=inserted,
        message=f"{len(stations) - len(failures)}/{len(stations)} stations updated; {len(failures)} provider failures.",
    )
    session.commit()
    return {
        "source": "openaq",
        "status": status,
        "stations_attempted": len(stations),
        "failures": failures,
        "inserted": inserted,
    }


def ingest_open_meteo(session: Session, *, station_key: str, hours: int = 168) -> dict:
    """Model layer for one location, written with data_kind='modeled'."""
    station = repository.get_station(session, station_key)
    if not station:
        return {"source": "open_meteo", "status": "error", "reason": "unknown_station", "inserted": 0}
    try:
        records = open_meteo.modeled_records(
            station.latitude,
            station.longitude,
            station_key=station.key,
            past_days=max(1, hours // 24),
            forecast_days=2,
        )
    except open_meteo.AdapterUnavailable as exc:
        repository.record_ingest_run(
            session,
            source_key="open_meteo",
            kind="model",
            status="failed",
            records_written=0,
            message=str(exc),
        )
        session.commit()
        return {"source": "open_meteo", "status": "failed", "reason": str(exc), "inserted": 0}

    stats = repository.upsert_readings(session, records)
    repository.record_ingest_run(
        session,
        source_key="open_meteo",
        kind="model",
        status="ok",
        records_written=stats["inserted"],
        message=f"{station.key}: model layer refreshed ({len(records)} hourly rows).",
    )
    session.commit()
    return {"source": "open_meteo", "status": "ok", **stats}


def register_demo_station(
    session: Session,
    *,
    key: str,
    name: str,
    city: str,
    province: str,
    latitude: float,
    longitude: float,
    provider_station_id: Optional[str] = None,
    note: str = "",
) -> Station:
    """Create or update a station row (used by seed scripts and admin tooling)."""
    station = repository.get_station(session, key)
    payload = dict(
        name=name,
        city=city,
        province=province,
        latitude=latitude,
        longitude=longitude,
        provider_station_id=provider_station_id,
        note=note,
    )
    if station:
        for field, value in payload.items():
            setattr(station, field, value)
    else:
        station = Station(key=key, **payload)
        session.add(station)
    session.commit()
    return station
