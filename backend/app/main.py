"""AIRWISE Nepal — FastAPI application entrypoint.

Run locally:
    uvicorn app.main:app --reload --port 8000

Then the Streamlit / Next.js interface can point at http://localhost:8000/api/v1.

Startup does three things only: create tables, insert the source/station
catalogues, and load the offline demo dataset when the store is empty. No
provider is contacted at startup, so the API is usable without credentials.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import get_db, SessionLocal
from .routers import aqi, admin, explain, health, stations
from .services import repository

logging.basicConfig(level=get_settings().log_level)
logger = logging.getLogger("airwise")

DESCRIPTION = """
AIRWISE Nepal backend. Makes reported particulate readings easier to interpret
through source labels, comparable trends and plain-language explanations.

Rules the API enforces:

* every value names its source, data kind (measured / modeled), unit, averaging
  period, observation time, retrieval time and age;
* missing hours are reported as gaps and never filled;
* comparisons only cover compatible sources, data kinds and periods;
* a concentration is always distinguishable from an AQI category;
* with no approved data, an empty state with a reason is returned instead of a
  fabricated value.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    try:
        with SessionLocal() as db:
            summary = repository.init_db_and_seed(db)
        logger.info("storage ready: %s", summary)
    except Exception as exc:  # keep the API up; /api/health reports the state
        logger.warning("startup storage check failed: %s", exc)
    yield


app = FastAPI(
    title=get_settings().app_name,
    description=DESCRIPTION,
    version=__import__("app", fromlist=["__version__"]).__version__,
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PREFIX = get_settings().api_prefix
app.include_router(health.router, prefix=PREFIX)
app.include_router(stations.router, prefix=PREFIX)
app.include_router(aqi.router, prefix=PREFIX)
app.include_router(explain.router, prefix=PREFIX)
app.include_router(admin.router, prefix=PREFIX)


@app.get("/", include_in_schema=False)
def index() -> dict:
    return {
        "service": "AIRWISE Nepal API",
        "docs": "/docs",
        "prefix": PREFIX,
        "endpoints": [
            f"GET {PREFIX}/health",
            f"GET {PREFIX}/stations",
            f"GET {PREFIX}/stations/{{station_key}}",
            f"GET {PREFIX}/series?station=kathmandu-phora&pollutant=pm25&hours=72",
            f"GET {PREFIX}/readings?station=kathmandu-phora&pollutant=pm10&hours=48",
            f"GET {PREFIX}/coverage?station=kathmandu-phora&pollutant=pm25&hours=168",
            f"GET {PREFIX}/aqi/latest?station=kathmandu-phora&pollutant=pm25",
            f"GET {PREFIX}/aqi/compare?stations=kathmandu-phora,lalitpur-pulchowk&pollutant=pm25&hours=72",
            f"GET {PREFIX}/aqi/breakpoints?pollutant=pm25",
            f"GET {PREFIX}/explain?station=kathmandu-phora&pollutant=pm25&lang=ne",
            f"GET {PREFIX}/explain/flags?lang=en",
            f"POST {PREFIX}/admin/seed",
            f"POST {PREFIX}/ingest/demo",
            f"POST {PREFIX}/ingest/openaq",
            f"POST {PREFIX}/ingest/open-meteo?station=kathmandu-phora",
            f"GET {PREFIX}/admin/ingest-runs",
        ],
    }


# Re-exported for tests and for anyone embedding the app.
get_db = get_db  # noqa: F811
