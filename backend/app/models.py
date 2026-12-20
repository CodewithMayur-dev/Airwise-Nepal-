"""Relational data contract.

Each stored record carries: source, station identifier, coordinates (via the
station), pollutant, value, unit, observation time, retrieval time, averaging
period, data kind and quality flags. Unknown fields stay unknown (NULL), never
imputed or fabricated.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

# Normalised internal pollutant keys.
POLLUTANTS = ("pm25", "pm10", "no2", "so2", "o3", "co")
DATA_KINDS = ("measured", "modeled", "synthetic")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Source(Base):
    """A documented upstream data provider and its reuse terms."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    provider: Mapped[str] = mapped_column(String(160))
    base_url: Mapped[str] = mapped_column(String(255), default="")
    # Reuse terms / attribution are shown in the UI next to every value.
    license_note: Mapped[str] = mapped_column(Text, default="")
    attribution: Mapped[str] = mapped_column(String(255), default="")
    data_kind: Mapped[str] = mapped_column(String(16), default="measured")
    is_model: Mapped[bool] = mapped_column(Boolean, default=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    coverage_note: Mapped[str] = mapped_column(Text, default="")

    readings: Mapped[list["Reading"]] = relationship(back_populates="source")


class Station(Base):
    """A supported location: a monitor, a reference site or a model grid point."""

    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    city: Mapped[str] = mapped_column(String(120), index=True)
    province: Mapped[str] = mapped_column(String(120), default="")
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    elevation_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kathmandu")
    provider_station_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    note: Mapped[str] = mapped_column(Text, default="")

    readings: Mapped[list["Reading"]] = relationship(back_populates="station")


class Reading(Base):
    """One normalised observation or model value."""

    __tablename__ = "readings"
    __table_args__ = (
        UniqueConstraint(
            "station_id",
            "source_id",
            "pollutant",
            "averaging_period",
            "observed_at_utc",
            name="uq_reading_identity",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)

    pollutant: Mapped[str] = mapped_column(String(12), index=True)
    value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(16), default="ug/m3")
    averaging_period: Mapped[str] = mapped_column(String(12), default="1h")

    data_kind: Mapped[str] = mapped_column(String(16), default="measured")
    observed_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    retrieved_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # Forecast provenance (only for the clearly labelled model layer).
    model_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    forecast_issue_at_utc: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Comma separated machine flags, e.g. "stale,negative_value"
    quality_flags: Mapped[str] = mapped_column(String(255), default="")
    original_ref: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    station: Mapped[Station] = relationship(back_populates="readings")
    source: Mapped[Source] = relationship(back_populates="readings")

    @property
    def flag_list(self) -> list[str]:
        return [flag for flag in (self.quality_flags or "").split(",") if flag]


class IngestRun(Base):
    """Audit trail for every retrieval attempt, success or failure."""

    __tablename__ = "ingest_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_key: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(32), default="observations")
    status: Mapped[str] = mapped_column(String(32), default="ok")
    started_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at_utc: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    records_written: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str] = mapped_column(Text, default="")
