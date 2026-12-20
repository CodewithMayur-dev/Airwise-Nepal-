"""AQI maths tests. Every expectation cites the documented breakpoint table."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.aqi import (
    aqi_from_concentration,
    category_bounds,
    category_from_aqi,
    concentration_from_aqi,
    describe_breakpoints,
    nowcast,
    rolling_mean,
)
from app.services.coverage import compatibility, coverage_ratio, find_gaps, hour_grid, local_label


def test_pm25_zero_is_good():
    assert aqi_from_concentration("pm25", 0.0) == 0
    assert aqi_from_concentration("pm25", 9.0) == 50


def test_pm25_moderate_and_unhealthy():
    # 35.4 ug/m3 -> index 100 (top of Moderate, 2024 revision)
    assert aqi_from_concentration("pm25", 35.4) == 100
    # Linear interpolation: 20 ug/m3 sits inside 9.1..35.4 -> 51..100
    assert 70 <= aqi_from_concentration("pm25", 20.0) <= 78


def test_pm25_hazardous_floor():
    assert aqi_from_concentration("pm25", 225.5) == 301


def test_negative_and_non_finite_return_none():
    # A non-finite or negative value is reported as unavailable, never clamped
    # into a category.
    assert aqi_from_concentration("pm25", -5.0) is None
    assert aqi_from_concentration("pm25", float("nan")) is None
    assert aqi_from_concentration("pm25", float("inf")) is None


def test_nowcast_rising_series_sits_between_mean_and_latest():
    series = [100.0] + [10.0] * 11
    result = nowcast(series)
    assert result["value"] is not None
    mean = sum(series) / len(series)
    # EPA weight truncation (wc >= 0.5) makes the newest hour dominate the mean
    # but never reach the latest reading.
    assert mean < result["value"] < max(series)


def test_round_trip_with_documented_table():
    for pollutant in ("pm25", "pm10", "no2", "so2", "o3", "co"):
        table = describe_breakpoints(pollutant)
        assert table, pollutant
        for row in table:
            mid = (row["concentration_low"] + row["concentration_high"]) / 2
            index = aqi_from_concentration(pollutant, mid)
            assert index is not None
            assert row["index_low"] <= index <= row["index_high"]


def test_category_bounds_are_contiguous():
    ranges = [category_bounds(i) for i in range(1, 7)]
    assert ranges[0][0] == 0
    for (low, high), (next_low, _next_high) in zip(ranges, ranges[1:]):
        assert high + 1 == next_low
    assert category_from_aqi(50) == 1
    assert category_from_aqi(151) == 4


def test_concentration_from_aqi_inverts_index():
    assert concentration_from_aqi("pm25", 50) == 9.0
    assert 9.0 < concentration_from_aqi("pm25", 75) < 35.4


# ---------------------------------------------------------------------------
# NowCast
# ---------------------------------------------------------------------------


def _hours(values):
    start = datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc)
    return {start + timedelta(hours=i): value for i, value in enumerate(values)}


def test_nowcast_flat_series():
    series = [40.0] * 12
    result = nowcast(series)
    assert result["value"] == 40.0
    assert result["reason"] is None


def test_nowcast_rising_series_sits_between_mean_and_latest():
    series = [100.0] + [10.0] * 11
    result = nowcast(series)
    assert result["value"] is not None
    mean = sum(series) / len(series)
    # EPA weight truncation (wc >= 0.5) makes the newest hour dominate the mean
    # but never reach the latest reading.
    assert mean < result["value"] < max(series)


def test_nowcast_needs_two_recent_hours():
    series = [None, None, 30.0] + [40.0] * 9
    result = nowcast(series)
    assert result["value"] is None
    assert result["reason"] == "insufficient_recent_hours"


def test_nowcast_reports_coverage():
    series = [40.0, 41.0, None, None, None, None, None, None, None, None, None, None]
    result = nowcast(series)
    assert result["value"] is not None
    assert result["coverage"] == pytest.approx(2 / 12, abs=1e-3)


def test_rolling_mean_refuses_low_coverage():
    hours = hour_grid(datetime(2024, 1, 1, tzinfo=timezone.utc), datetime(2024, 1, 1, 5, tzinfo=timezone.utc))
    values = [10.0, 12.0, None, None, None, 40.0]
    points = list(zip(hours, values))
    result = rolling_mean(points, 6, minimum_coverage=0.75)
    assert result[-1]["insufficient"] is True


# ---------------------------------------------------------------------------
# Coverage and compatibility
# ---------------------------------------------------------------------------


def test_find_gaps_groups_contiguous_missing_hours():
    grid = hour_grid(datetime(2024, 1, 1, tzinfo=timezone.utc), datetime(2024, 1, 1, 5, tzinfo=timezone.utc))
    values = [10.0, None, None, None, 20.0, 21.0]
    gaps = find_gaps(grid, values, minimum_length=2)
    assert len(gaps) == 1
    assert gaps[0]["hours"] == 3
    assert "NPT" in gaps[0]["start_local"]


def test_local_label_is_npt():
    moment = datetime(2024, 1, 1, 5, 0, tzinfo=timezone.utc)
    assert local_label(moment) == "2024-01-01 10:45 NPT"


def test_coverage_ratio_ignores_missing():
    assert coverage_ratio([1.0, None, None, 4.0]) == 0.5
    assert coverage_ratio([]) == 0.0


def test_observations_and_models_are_never_compared():
    measured = {"source_key": "openaq", "data_kind": "measured", "averaging_period": "1h", "unit": "ug/m3"}
    modeled = {"source_key": "open_meteo", "data_kind": "modeled", "averaging_period": "1h", "unit": "ug/m3"}
    comparable, note = compatibility([measured, modeled])
    assert comparable is False
    assert "data kinds" in note


def test_same_source_series_are_comparable():
    first = {"source_key": "openaq", "data_kind": "measured", "averaging_period": "1h", "unit": "ug/m3"}
    second = dict(first)
    comparable, note = compatibility([first, second])
    assert comparable is True
    assert "can be compared" in note
