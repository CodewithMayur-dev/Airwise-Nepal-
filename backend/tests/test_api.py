"""API-level tests against an in-memory store, seeded with the demo dataset."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.services import repository

NPT_LABEL = "NPT"


@pytest.fixture()
def client(monkeypatch):
    # A shared in-memory connection: without StaticPool each new session would
    # see an empty database.
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(bind=test_engine)
    monkeypatch.setattr("app.services.repository.engine", test_engine)
    monkeypatch.setattr("app.db.engine", test_engine)
    monkeypatch.setattr("app.db.SessionLocal", TestingSession)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestingSession() as db:
        repository.init_db_and_seed(db, include_demo=True)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_reports_counts(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["stations"] >= 8
    assert payload["readings"] > 0


def test_station_catalogue_is_attributed(client):
    response = client.get("/api/v1/stations")
    assert response.status_code == 200
    stations = response.json()
    assert len(stations) >= 8
    assert all(station["timezone"] == "Asia/Kathmandu" for station in stations)


def test_series_labels_gaps_and_coverage(client):
    response = client.get("/api/v1/series?station=pokhara-lakeside&pollutant=pm25&hours=120")
    assert response.status_code == 200
    payload = response.json()
    assert payload["timezone_label"].endswith("NPT, UTC+05:45)")
    assert payload["hours_requested"] == 120
    assert payload["coverage_ratio"] < 1.0
    assert payload["gaps"], "the demo series must contain an explained gap"
    missing = [point for point in payload["points"] if point["value"] is None]
    assert missing
    assert all("missing" in point["quality_flags"] for point in missing)


def test_latest_distinguishes_concentration_from_category(client):
    response = client.get("/api/v1/aqi/latest?station=kathmandu-phora&pollutant=pm25")
    assert response.status_code == 200
    payload = response.json()
    assert payload["value"] is not None
    assert payload["aqi"] is not None
    assert payload["basis"] == "nowcast"
    assert "Concentration" in payload["concentration_statement"]
    assert payload["provenance"]["unit"] == "ug/m3"
    assert payload["provenance"]["data_kind"] == "synthetic"
    assert payload["breakpoints_used"]


def test_compare_refuses_to_mix_measured_and_modeled(client):
    response = client.get("/api/v1/aqi/compare?stations=kathmandu-phora,dhangadhi-geta&pollutant=pm25&hours=72")
    assert response.status_code == 200
    payload = response.json()
    assert payload["comparable"] is False
    assert "Comparison refused" in payload["compatibility_note"]
    assert all(row["excluded_reason"] == "incompatible_series" for row in payload["rows"])


def test_compare_allows_compatible_series(client):
    response = client.get(
        "/api/v1/aqi/compare?stations=kathmandu-phora,lalitpur-pulchowk&pollutant=pm25&hours=72"
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["comparable"] is True
    assert all(row["coverage_ratio"] > 0.5 for row in payload["rows"])
    assert all(row["first_common_time_utc"] for row in payload["rows"])


def test_explain_is_available_in_nepali(client):
    response = client.get("/api/v1/explain?station=kathmandu-phora&pollutant=pm25&lang=ne")
    assert response.status_code == 200
    payload = response.json()
    assert payload["lang"] == "ne"
    assert "सान्द्रता" in payload["explanation"]["aqi_vs_concentration"]


def test_unknown_station_is_a_404_not_a_zero(client):
    response = client.get("/api/v1/series?station=does-not-exist&pollutant=pm25")
    assert response.status_code == 404


def test_breakpoints_are_published(client):
    response = client.get("/api/v1/aqi/breakpoints?pollutant=pm25")
    assert response.status_code == 200
    payload = response.json()
    assert payload["unit"] == "ug/m3"
    assert payload["breakpoints"][0] == {
        "category": "Good",
        "index_low": 0,
        "index_high": 50,
        "concentration_low": 0.0,
        "concentration_high": 9.0,
    }


def test_ingest_openaq_reports_being_skipped(client):
    response = client.post("/api/v1/ingest/openaq")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "skipped"
    assert payload["inserted"] == 0
