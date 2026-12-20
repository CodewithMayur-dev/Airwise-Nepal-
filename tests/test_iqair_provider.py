import unittest
from unittest.mock import patch

from iqair_provider import IQAirError, fetch_city_aqi, parse_city_response


class IQAirTests(unittest.TestCase):
    def test_valid_city(self):
        result = parse_city_response({"status": "success", "data": {
            "city": "Kathmandu", "country": "Nepal", "current": {"pollution": {
                "aqius": 42, "ts": "2020-01-01T00:00:00Z", "mainus": "p2"}}}})
        self.assertEqual(result["aqi_us"], 42)
        self.assertEqual(result["timestamp"].utcoffset().total_seconds(), 0)

    def test_rejects_missing_and_failed_data(self):
        for payload in ({"status": "fail"}, {}, {"status": "success", "data": {}}):
            with self.assertRaises(IQAirError):
                parse_city_response(payload)

    def test_no_request_without_key(self):
        with patch("iqair_provider.urlopen") as request:
            with self.assertRaises(IQAirError):
                fetch_city_aqi(27.7, 85.3, "")
            request.assert_not_called()

    def test_request_failure_is_display_safe(self):
        with patch("iqair_provider.urlopen", side_effect=OSError("secret URL")):
            with self.assertRaises(IQAirError) as error:
                fetch_city_aqi(27.7, 85.3, "test-key")
            self.assertNotIn("test-key", str(error.exception))
            self.assertNotIn("secret URL", str(error.exception))
