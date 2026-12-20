"""Pydantic request/response schemas.

Nothing here invents a value: fields are Optional and the API returns an
explicit ``unavailable_reason`` instead of a fabricated number.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Pollutant = Literal["pm25", "pm10", "no2", "so2", "o3", "co"]
DataKind = Literal["measured", "modeled", "synthetic"]
AveragingPeriod = Literal["1h", "8h", "24h"]
Lang = Literal["en", "ne"]


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    provider: str
    base_url: str
    license_note: str
    attribution: str
    data_kind: DataKind
    is_model: bool
    enabled: bool
    coverage_note: str


class StationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    city: str
    province: str
    latitude: float
    longitude: float
    elevation_m: Optional[float] = None
    timezone: str
    provider_station_id: Optional[str] = None
    is_active: bool
    note: str


class ReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    station_key: str
    source_key: str
    pollutant: Pollutant
    value: Optional[float] = None
    unit: str
    averaging_period: AveragingPeriod
    data_kind: DataKind
    observed_at_utc: datetime
    retrieved_at_utc: datetime
    model_name: Optional[str] = None
    forecast_issue_at_utc: Optional[datetime] = None
    quality_flags: list[str] = Field(default_factory=list)
    original_ref: Optional[str] = None


class Provenance(BaseModel):
    """Who produced the number, how fresh it is, and under what terms."""

    source_key: str
    source_name: str
    provider: str
    attribution: str
    license_note: str
    data_kind: DataKind
    unit: str
    averaging_period: AveragingPeriod
    observed_at_utc: Optional[datetime] = None
    retrieved_at_utc: Optional[datetime] = None
    age_hours: Optional[float] = None
    stale: bool = False
    timezone_label: str = "Asia/Kathmandu (NPT, UTC+05:45)"
    quality_flags: list[str] = Field(default_factory=list)
    unavailable_reason: Optional[str] = None


class AqiBreakpointOut(BaseModel):
    category: str
    index_low: int
    index_high: int
    concentration_low: float
    concentration_high: float


class AqiOut(BaseModel):
    station_key: str
    pollutant: Pollutant
    value: Optional[float] = None
    unit: str
    scale: str = "US EPA AQI (2024 revision)"
    scale_reference: str = "https://www.epa.gov/aqi"
    aqi: Optional[int] = None
    category: Optional[str] = None
    category_ne: Optional[str] = None
    color: Optional[str] = None
    basis: Literal["nowcast", "24h_mean", "8h_mean", "1h_mean"]
    basis_hours: float
    input_points: int
    coverage_ratio: Optional[float] = None
    provenance: Optional[Provenance] = None
    concentration_statement: str = ""
    unavailable_reason: Optional[str] = None
    breakpoints_used: list[AqiBreakpointOut] = Field(default_factory=list)


class SeriesPoint(BaseModel):
    time_utc: datetime
    time_local: str
    value: Optional[float] = None
    data_kind: DataKind
    source_key: str
    unit: str
    averaging_period: AveragingPeriod
    quality_flags: list[str] = Field(default_factory=list)


class SeriesOut(BaseModel):
    station_key: str
    pollutant: Pollutant
    unit: str
    averaging_period: AveragingPeriod
    timezone_label: str
    points: list[SeriesPoint]
    hours_requested: int
    hours_with_data: int
    coverage_ratio: float
    gaps: list[dict] = Field(default_factory=list)
    unavailable_reason: Optional[str] = None


class CompareRow(BaseModel):
    station_key: str
    station_name: str
    source_key: str
    data_kind: DataKind
    aqi: Optional[int] = None
    concentration: Optional[float] = None
    unit: str
    category: Optional[str] = None
    coverage_ratio: float
    first_common_time_utc: Optional[datetime] = None
    last_common_time_utc: Optional[datetime] = None
    excluded_reason: Optional[str] = None


class CompareOut(BaseModel):
    pollutant: Pollutant
    unit: str
    averaging_period: AveragingPeriod
    comparable: bool
    compatibility_note: str
    window_hours: int
    rows: list[CompareRow]


class Explanation(BaseModel):
    lang: Lang
    units: str
    aqi_vs_concentration: str
    gaps: str
    scale: str
    scale_reference: str
    guidance: str
    staleness: str
    disclaimer: str


class ExplanationOut(BaseModel):
    station_key: Optional[str] = None
    pollutant: Optional[Pollutant] = None
    lang: Lang
    explanation: Explanation


class HealthOut(BaseModel):
    status: str
    env: str
    database: str
    openaq_configured: bool
    readings: int
    stations: int
    version: str
