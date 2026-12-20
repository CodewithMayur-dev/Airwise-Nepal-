import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from decision_support import Evidence, advisory_text, assess_school_evidence


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.record = Evidence("measured", "verified source", self.now, "PM2.5",
                               "µg/m³", 24, 20, True, True)

    def test_model_cannot_support_school_decision(self):
        self.assertEqual(assess_school_evidence(None, self.now)[0], "Unavailable")
        self.assertEqual(assess_school_evidence(
            replace(self.record, kind="modeled"), self.now)[0], "Unavailable")

    def test_unverified_and_incompatible_records(self):
        for record in (replace(self.record, local_verified=False),
                       replace(self.record, quality_verified=False),
                       replace(self.record, averaging_hours=1),
                       replace(self.record, unit="ppm"),
                       replace(self.record, value=float("nan"))):
            self.assertEqual(assess_school_evidence(record, self.now)[0], "Unverified")

    def test_freshness(self):
        for offset in (-3, 1):
            record = replace(self.record, observed_at=self.now + timedelta(hours=offset))
            self.assertEqual(assess_school_evidence(record, self.now)[0], "Stale")

    def test_verified_evidence_requires_policy(self):
        self.assertEqual(assess_school_evidence(self.record, self.now)[0], "Policy review required")

    def test_advisory_discloses_limitations(self):
        self.assertIn("not been verified", advisory_text("Kathmandu"))


if __name__ == "__main__":
    unittest.main()
