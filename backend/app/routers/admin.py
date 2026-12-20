"""/ingest and /admin — data operations (protected in a real deployment)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..services import ingest, repository

router = APIRouter(tags=["admin"])


@router.post("/admin/seed")
def seed(
    force: bool = Query(False, description="Wipe stored readings and reload the demo dataset"),
    db: Session = Depends(get_db),
) -> dict:
    """Create catalogues and load the offline demo dataset.

    Safe to call repeatedly: existing identical records are skipped.
    """
    return repository.init_db_and_seed(db, force=force, include_demo=True)


@router.post("/ingest/demo")
def ingest_demo_route(
    hours: int = Query(336, ge=1, le=720),
    db: Session = Depends(get_db),
) -> dict:
    return ingest.ingest_demo(db, hours=hours)


@router.post("/ingest/openaq")
def ingest_openaq_route(
    city: str | None = Query(None),
    hours: int = Query(72, ge=1, le=720),
    db: Session = Depends(get_db),
) -> dict:
    """Fetch observations. Returns a skipped/partial status instead of failing silently."""
    return ingest.ingest_openaq(db, city=city, hours=hours)


@router.post("/ingest/open-meteo")
def ingest_open_meteo_route(
    station: str = Query(..., description="Station key"),
    hours: int = Query(168, ge=24, le=720),
    db: Session = Depends(get_db),
) -> dict:
    result = ingest.ingest_open_meteo(db, station_key=station, hours=hours)
    if result.get("status") == "error":
        raise HTTPException(status_code=400, detail=str(result))
    return result


@router.get("/admin/ingest-runs")
def ingest_runs(limit: int = Query(20, ge=1, le=200), db: Session = Depends(get_db)) -> list[dict]:
    from ..models import IngestRun
    from ..normalization import to_utc

    runs = db.query(IngestRun).order_by(IngestRun.started_at_utc.desc()).limit(limit).all()
    return [
        {
            "id": run.id,
            "source_key": run.source_key,
            "kind": run.kind,
            "status": run.status,
            "started_at_utc": to_utc(run.started_at_utc),
            "finished_at_utc": to_utc(run.finished_at_utc) if run.finished_at_utc else None,
            "records_written": run.records_written,
            "message": run.message,
        }
        for run in runs
    ]
