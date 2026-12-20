from datetime import datetime, timedelta, timezone

from app.aqi import nowcast
from app.services.anomaly import score
from app.adapters import openaq
from app.db import Base
from app.models import Reading, Source, Station
from app.services.aqi_service import latest_for_station
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def test_nowcast_uses_age_weights_and_handles_zero():
    assert nowcast([100.0, 0.0, 0.0])["value"] == 57.1
    assert nowcast([0.0, 0.0, 0.0])["value"] == 0.0
    assert nowcast([None, None, 30.0])["value"] is None


def test_anomaly_preserves_positions_and_uses_past_only():
    values = [float(i % 5 + 1) for i in range(15)] + [None, 100.0]
    result = score(values)
    assert len(result) == len(values)
    assert result[-2]["status"] == "missing"
    assert result[:-1] == score(values[:-1])


def test_openaq_uses_sensor_metadata_and_hour_period(monkeypatch):
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    stamp = (now - timedelta(hours=1)).isoformat()
    monkeypatch.setattr(openaq, "_request", lambda path, params=None: {
        "results": [{"value": 12, "parameter": {"id": 2, "name": "pm25", "units": "ug/m3"},
                     "period": {"datetimeFrom": {"utc": stamp}}}]
    })
    rows = openaq.recent_history_records("site", "123", sensors_id=987, hours=3)
    assert len(rows) == 1
    assert rows[0]["pollutant"] == "pm25"
    assert rows[0]["original_ref"].endswith("/987")
    assert rows[0]["observed_at_utc"] == datetime.fromisoformat(stamp)


def test_aqi_does_not_fill_measured_history_with_model_values():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    with Session(engine) as db:
        station = Station(key="test", name="Test", city="Test", latitude=27, longitude=85)
        measured = Source(key="observed", name="Observed", provider="Test", data_kind="measured")
        model = Source(key="model", name="Model", provider="Test", data_kind="modeled")
        db.add_all([station, measured, model])
        db.flush()
        for offset, source in ((0, measured), (1, model), (2, model)):
            db.add(Reading(station_id=station.id, source_id=source.id, pollutant="pm25",
                           value=20.0, unit="ug/m3", averaging_period="1h",
                           data_kind=source.data_kind, observed_at_utc=now-timedelta(hours=offset),
                           retrieved_at_utc=now))
        db.commit()
        result = latest_for_station(db, station, "pm25")
        assert result["aqi"] is None
        assert result["unavailable_reason"] == "insufficient_recent_hours"
        assert result["provenance"]["source_key"] == "observed"
