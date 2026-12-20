"""/api/health — dependency and data-availability probe."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..schemas import HealthOut
from ..services import repository

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
def health(db: Session = Depends(get_db)) -> HealthOut:
    settings = get_settings()
    database = "ok"
    counts = {"readings": 0, "stations": 0, "sources": 0}
    try:
        db.execute(text("select 1"))
        counts = repository.counts(db)
    except Exception as exc:  # surface the reason instead of lying about health
        database = f"error: {exc.__class__.__name__}"
    status = "ok" if database == "ok" else "degraded"
    return HealthOut(
        status=status,
        env=settings.env,
        database=database,
        openaq_configured=settings.openaq_enabled,
        readings=counts.get("readings", 0),
        stations=counts.get("stations", 0),
        version=__import__("app", fromlist=["__version__"]).__version__,
    )
