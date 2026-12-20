"""Normalisation tests: units, timestamps, dedupe and quality flags."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.normalization import (
    canonical_pollutant,
    convert_unit,
    dedupe,
    flag_string,
    hour_series,
    normalise_text,
    quality_flags,
    to_utc,
)


def test_pollutant_aliases():
    assert canonical_pollutant("PM2.5") == "pm25"
    assert canonical_pollutant("pm2_5") == "pm25"
    with pytest.raises(ValueError):
        canonical_pollutant("pm1")


def test_unit_aliases_normalise():
    assert convert_unit(12.0, "µg/m³", "pm25")[1] == "ug/m3"
    assert convert_unit(12.0, "ugm3", "pm25") == (12.0, "ug/m3")


def test_ppb_to_ug_m3_for_no2():
    # 46.0055 g/mol at 25 C, 1013 hPa -> 1 ppb NO2 = 1.88 ug/m3
    value, unit = convert_unit(1.0, "ppb", "no2")
    assert unit == "ug/m3"
    assert 1.85 <= value <= 1.92


def test_ppm_to_ug_m3_for_o3():
    value, _unit = convert_unit(0.1, "ppm", "o3")
    assert 195 <= value <= 200


def test_unknown_conversion_is_rejected():
    with pytest.raises(ValueError):
        convert_unit(1.0, "ppb", "pm25")


def test_to_utc_handles_naive_and_z():
    naive = to_utc("2024-01-01T05:45:00")
    assert naive.utcoffset() == timedelta(0)
    zulu = to_utc("2024-01-01T05:45:00Z")
    assert zulu.hour == 5


def test_quality_flags_mark_stale_and_negative():
    observed = datetime.now(timezone.utc) - timedelta(hours=30)
    flags = quality_flags(
        value=-3.0,
        observed_at_utc=observed,
        retrieved_at_utc=datetime.now(timezone.utc),
        stale_after_hours=8.0,
    )
    assert "negative_value" in flags
    assert "stale" in flags


def test_quality_flags_detect_extreme_spike():
    observed = datetime.now(timezone.utc)
    retrieved = datetime.now(timezone.utc)
    flags = quality_flags(
        value=900.0,
        observed_at_utc=observed,
        retrieved_at_utc=retrieved,
        stale_after_hours=8.0,
        neighbours=[60.0, 62.0, 65.0, 61.0],
    )
    assert "extreme_spike" in flags


def test_flag_string_is_stable_and_deduped():
    text = flag_string(["stale", "negative_value", "stale"])
    # Flags come back de-duplicated in the documented definition order.
    assert text == "stale,negative_value"
    assert len(set(text.split(","))) == len(text.split(","))


def test_dedupe_keeps_first_record():
    records = [
        {"station_key": "a", "pollutant": "pm25", "averaging_period": "1h", "observed_at_utc": 1, "value": 1},
        {"station_key": "a", "pollutant": "pm25", "averaging_period": "1h", "observed_at_utc": 1, "value": 2},
    ]
    kept, removed = dedupe(records)
    assert removed == 1
    assert kept[0]["value"] == 1


def test_hour_series_is_inclusive():
    start = datetime(2024, 1, 1, 0, tzinfo=timezone.utc)
    grid = hour_series(start, start + timedelta(hours=3))
    assert len(grid) == 4


def test_normalise_text_collapses_whitespace():
    assert normalise_text("  Phora   Durbar\n") == "Phora Durbar"
