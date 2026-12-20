"""Conservative decision support for school staff."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import isfinite


@dataclass(frozen=True)
class Evidence:
    kind: str
    source: str
    observed_at: datetime
    pollutant: str
    unit: str
    averaging_hours: int
    value: float
    quality_verified: bool = False
    local_verified: bool = False


def assess_school_evidence(evidence: Evidence | None, now: datetime) -> tuple[str, str]:
    """Return an evidence status. School actions require a separately approved policy."""
    if evidence is None or evidence.kind != "measured":
        return "Unavailable", "Only model estimates are available. These cannot establish conditions at a school."
    if not evidence.local_verified or not evidence.quality_verified or not evidence.source:
        return "Unverified", "Local relevance, source and measurement quality must be verified."
    if evidence.observed_at.tzinfo is None or now.tzinfo is None:
        return "Unverified", "A timezone is required for freshness checks."
    age = now - evidence.observed_at
    if age < timedelta(0) or age > timedelta(hours=2):
        return "Stale", "The reading is outside the prototype's two hour freshness window."
    if (evidence.pollutant not in {"PM2.5", "PM10"} or evidence.unit != "µg/m³"
            or evidence.averaging_hours != 24 or not isfinite(evidence.value) or evidence.value < 0):
        return "Unverified", "A valid 24 hour particulate average in µg/m³ is required."
    return "Policy review required", "Verified evidence still requires an approved school action policy."


def advisory_text(location: str) -> str:
    """Draft a factual notice without prescribing activity restrictions."""
    return (
        f"School air quality update for {location}: AIRWISE currently displays regional model "
        "estimates. School site measurements have not been verified. Staff should consult "
        "the school's established procedures and relevant local authorities for activity decisions."
    )
