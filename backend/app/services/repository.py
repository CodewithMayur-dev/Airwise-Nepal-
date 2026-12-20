"""Persistence-facing queries and the demo seed.

All reads return plain dictionaries shaped like the Pydantic schemas, so the
routers stay thin and the analysis services stay free of SQLAlchemy details.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..adapters import demo
from ..config import get_settings
from ..db import Base, engine
from ..models import IngestRun, Reading, Source, Station
from ..normalization import flag_string, quality_flags, to_utc, utcnow

SOURCE_DEFINITIONS: tuple[dict, ...] = (
    {
        "key": demo.SOURCE_KEY,
        "name": demo.SOURCE_NAME,
        "provider": "AIRWISE demo generator",
        "base_url": "",
        "license_note": "Synthetic development data. Never used for a claim about real air quality.",
        "attribution": "AIRWISE demo seed",
        "data_kind": "synthetic",
        "is_model": False,
        "coverage_note": "Deterministic hourly PM2.5/PM10 with deliberate gaps and a stale site.",
    },
    {
        "key": demo.MODEL_SOURCE_KEY,
        "name": demo.MODEL_SOURCE_NAME,
        "provider": "AIRWISE demo generator",
        "base_url": "",
        "license_note": "Synthetic development data.",
        "attribution": "AIRWISE demo seed",
        "data_kind": "synthetic",
        "is_model": True,
        "coverage_note": "Model-labelled demo series used where the demo has no instrument.",
    },
    {
        "key": "openaq",
        "name": "OpenAQ v3 observations",
        "provider": "OpenAQ and upstream providers",
        "base_url": "https://api.openaq.org/v3",
        "license_note": "Per-provider terms. Verify Nepal coverage and reuse rights before publication.",
        "attribution": "OpenAQ contributors and listed upstream providers",
        "data_kind": "measured",
        "is_model": False,
        "coverage_note": "Requires OPENAQ_API_KEY. Coverage for Nepal must be confirmed per provider.",
    },
    {
        "key": "open_meteo",
        "name": "Open-Meteo air quality (model)",
        "provider": "Open-Meteo / CAMS",
        "base_url": "https://air-quality-api.open-meteo.com",
        "license_note": "CC BY 4.0 for non-commercial use; attribution required.",
        "attribution": "CAMS / Open-Meteo model output",
        "data_kind": "modeled",
        "is_model": True,
        "coverage_note": "Model grid layer. Never merged with observation series.",
    },
)


def init_db_and_seed(session: Session, *, force: bool = False, include_demo: bool = False) -> dict:
    """Create tables, insert catalogues and, if empty, load the demo dataset."""
    Base.metadata.create_all(bind=engine)
    _seed_sources(session)
    _seed_stations(session)
    # Persist the catalogues before loading data: with autoflush disabled the
    # stations would otherwise be invisible to the same transaction.
    session.commit()
    seeded = False
    existing = session.scalar(select(func.count()).select_from(Reading))
    if include_demo and (force or not existing):
        if force:
            demo_ids = select(Source.id).where(Source.key.in_([demo.SOURCE_KEY, demo.MODEL_SOURCE_KEY]))
            session.execute(Reading.__table__.delete().where(Reading.source_id.in_(demo_ids)))
        seeded = _seed_demo_readings(session)
    session.commit()
    return {
        "seeded_demo_data": seeded,
        "stations": session.scalar(select(func.count()).select_from(Station)) or 0,
        "readings": session.scalar(select(func.count()).select_from(Reading)) or 0,
    }


def _seed_sources(session: Session) -> None:
    for definition in SOURCE_DEFINITIONS:
        found = session.scalar(select(Source).where(Source.key == definition["key"]))
        if found:
            for field, value in definition.items():
                setattr(found, field, value)
            continue
        session.add(Source(**definition))


def _seed_stations(session: Session) -> None:
    for definition in demo.STATIONS:
        found = session.scalar(select(Station).where(Station.key == definition["key"]))
        if found:
            for field, value in definition.items():
                setattr(found, field, value)
            continue
        session.add(Station(**definition))


def _seed_demo_readings(session: Session) -> bool:
    settings = get_settings()
    stations = {station.key: station for station in session.scalars(select(Station)).all()}
    records = demo.generate_hourly_records(hours=min(settings.snapshot_max_hours, 336))
    upsert_readings(session, records)
    return bool(stations and records)


def upsert_readings(session: Session, records: Sequence[dict]) -> dict:
    """Insert normalised records, computing flags and skipping exact repeats."""
    settings = get_settings()
    stations = {station.key: station for station in session.scalars(select(Station)).all()}
    sources = {source.key: source for source in session.scalars(select(Source)).all()}
    existing = {
        (row[0], row[1], row[2], row[3], to_utc(row[4])): row[5]
        for row in session.execute(
            select(
                Reading.station_id,
                Reading.source_id,
                Reading.pollutant,
                Reading.averaging_period,
                Reading.observed_at_utc,
                Reading.value,
            )
        ).all()
    }

    inserted = 0
    skipped = 0
    for record in records:
        station = stations.get(record["station_key"])
        source = sources.get(record.get("source_key", ""))
        if not station or not source:
            skipped += 1
            continue
        observed = to_utc(record["observed_at_utc"])
        value = record.get("value")
        identity = (station.id, source.id, record["pollutant"],
                    record.get("averaging_period", "1h"), observed)
        if identity in existing:
            if value is None or existing[identity] == value:
                skipped += 1
                continue
            retrieved = to_utc(record.get("retrieved_at_utc") or utcnow())
            flags = quality_flags(
                value=value, observed_at_utc=observed, retrieved_at_utc=retrieved,
                stale_after_hours=settings.stale_after_hours,
                data_kind=record.get("data_kind", "measured"),
                unit_stated=record.get("unit_stated", True),
            )
            session.execute(
                Reading.__table__.update()
                .where(
                    Reading.station_id == station.id,
                    Reading.source_id == source.id,
                    Reading.pollutant == record["pollutant"],
                    Reading.averaging_period == identity[3],
                    Reading.observed_at_utc == observed,
                )
                .values(value=value, retrieved_at_utc=retrieved, quality_flags=flag_string(flags),
                        original_ref=record.get("original_ref"))
            )
            inserted += 1
            continue

        flags = quality_flags(
            value=value,
            observed_at_utc=observed,
            retrieved_at_utc=to_utc(record.get("retrieved_at_utc") or utcnow()),
            stale_after_hours=settings.stale_after_hours,
            data_kind=record.get("data_kind", "measured"),
            unit_stated=record.get("unit_stated", True),
        )
        session.add(
            Reading(
                station_id=station.id,
                source_id=source.id,
                pollutant=record["pollutant"],
                value=value,
                unit=record.get("unit", "ug/m3"),
                averaging_period=record.get("averaging_period", "1h"),
                data_kind=record.get("data_kind", "measured"),
                observed_at_utc=observed,
                retrieved_at_utc=to_utc(record.get("retrieved_at_utc") or utcnow()),
                model_name=record.get("model_name"),
                forecast_issue_at_utc=record.get("forecast_issue_at_utc"),
                quality_flags=flag_string(flags),
                original_ref=record.get("original_ref"),
            )
        )
        existing[identity] = value
        inserted += 1

    session.flush()
    return {"inserted": inserted, "skipped": skipped}


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------


def list_stations(session: Session, *, city: Optional[str] = None) -> list[Station]:
    query = select(Station).where(Station.is_active.is_(True))
    if city:
        query = query.where(func.lower(Station.city) == city.lower())
    return list(session.scalars(query.order_by(Station.city, Station.name)).all())


def get_station(session: Session, key: str) -> Optional[Station]:
    return session.scalar(select(Station).where(Station.key == key))


def get_source(session: Session, key: str) -> Optional[Source]:
    return session.scalar(select(Source).where(Source.key == key))


def series(
    session: Session,
    station: Station,
    pollutant: str,
    *,
    hours: int,
    data_kind: Optional[str] = None,
) -> list[Reading]:
    """Readings for one station/pollutant over the requested window.

    Only the most recent record per hour is returned: two providers may both
    have an hourly value, and the newest retrieval wins while the other stays
    available via ``/readings``.
    """
    end = utcnow()
    start = end - timedelta(hours=hours)
    query = (
        select(Reading)
        .where(
            Reading.station_id == station.id,
            Reading.pollutant == pollutant,
            Reading.observed_at_utc >= start,
            Reading.observed_at_utc <= end + timedelta(hours=1),
        )
        .order_by(Reading.observed_at_utc.desc(), Reading.retrieved_at_utc.desc())
    )
    if data_kind:
        query = query.where(Reading.data_kind == data_kind)
    rows = list(session.scalars(query).all())
    if rows:
        first = rows[0]
        signature = (first.source_id, first.data_kind, first.unit, first.averaging_period)
        rows = [row for row in rows if
                (row.source_id, row.data_kind, row.unit, row.averaging_period) == signature]
    seen_hours: set[datetime] = set()
    out: list[Reading] = []
    for row in rows:
        anchor = row.observed_at_utc.replace(minute=0, second=0, microsecond=0)
        if anchor in seen_hours:
            continue
        seen_hours.add(anchor)
        out.append(row)
    return sorted(out, key=lambda row: row.observed_at_utc)


def readings_table(
    session: Session,
    station: Station,
    pollutant: str,
    *,
    hours: int,
) -> list[Reading]:
    """Every stored record in the window, including duplicates across sources."""
    end = utcnow()
    start = end - timedelta(hours=hours)
    return list(
        session.scalars(
            select(Reading)
            .where(
                Reading.station_id == station.id,
                Reading.pollutant == pollutant,
                Reading.observed_at_utc >= start,
            )
            .order_by(Reading.observed_at_utc.desc())
        ).all()
    )


def counts(session: Session) -> dict:
    return {
        "readings": session.scalar(select(func.count()).select_from(Reading)) or 0,
        "stations": session.scalar(select(func.count()).select_from(Station)) or 0,
        "sources": session.scalar(select(func.count()).select_from(Source)) or 0,
    }


def record_ingest_run(session: Session, **kwargs) -> IngestRun:
    run = IngestRun(**kwargs, finished_at_utc=utcnow())
    session.add(run)
    return run
