import io
import json
import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from iqair_provider import IQAirError, distance_km, fetch_city_aqi, parse_city_response, validate_location


class LocationTests(unittest.TestCase):
    def setUp(self):
        self.result = {"city": "Kathmandu", "country": "Nepal", "coordinates": (27.7, 85.3)}

    def check(self, tolerance=5):
        # Synthetic test tolerance only, not an approved production policy.
        return validate_location("Kathmandu", (27.7, 85.3), self.result, tolerance)

    def test_match_and_no_policy(self):
        self.assertEqual(self.check()["status"], "valid_match")
        self.assertEqual(self.check(None)["status"], "distance_unverified")
        self.assertAlmostEqual(distance_km(27.7, 85.3, 27.7, 85.3), 0)

    def test_country_city_and_distance(self):
        self.result["country"] = "India"
        self.assertEqual(self.check()["status"], "country_mismatch")
        self.result.update(country="Nepal", city="Pokhara")
        self.assertEqual(self.check()["status"], "city_mismatch")
        self.result.update(city="Kathmandu", coordinates=(28, 85.3))
        self.assertEqual(self.check()["status"], "distance_exceeded")

    def test_coordinate_validation(self):
        self.result["coordinates"] = None
        self.assertEqual(self.check()["status"], "coordinates_missing")
        for coords in ((91, 85), (float("nan"), 85), ("27", 85), (27, 181)):
            self.result["coordinates"] = coords
            self.assertEqual(self.check()["status"], "coordinates_invalid")

    def test_geojson_order_and_metadata(self):
        payload = {"status": "success", "data": {"city": "Kathmandu", "country": "Nepal",
                   "location": {"coordinates": [85.3, 27.7]},
                   "current": {"pollution": {"aqius": 40, "ts": "2020-01-01T00:00:00Z"}}}}
        result = parse_city_response(payload)
        self.assertEqual(result["coordinates"], (27.7, 85.3))
        self.assertEqual(result["provider"], "IQAir")
        self.assertIsNotNone(result["retrieved_at"].tzinfo)

    def test_request_errors(self):
        cases = [
            (HTTPError("", 429, "", None, None), "rate_limit"),
            (HTTPError("", 503, "", None, None), "http_error"),
            (TimeoutError(), "timeout"),
            (URLError(TimeoutError()), "timeout"),
        ]
        for error, code in cases:
            with self.subTest(code=code), patch("iqair_provider.urlopen", side_effect=error):
                with self.assertRaises(IQAirError) as caught:
                    fetch_city_aqi(27, 85, "test")
                self.assertEqual(caught.exception.code, code)

    def test_bad_json_and_fields(self):
        with patch("iqair_provider.urlopen", return_value=io.BytesIO(b"invalid")):
            with self.assertRaises(IQAirError):
                fetch_city_aqi(27, 85, "test")
        with self.assertRaises(IQAirError):
            parse_city_response({"status": "success", "data": {}})
