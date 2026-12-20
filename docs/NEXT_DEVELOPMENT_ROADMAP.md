# Next development roadmap

## 1. Validate IQAir locality and failure states

- Objective: prevent a nearby city's AQI from being mistaken for the selected location.
- Requirements: retain returned coordinates, city and country; define a documented distance and locality policy; show unavailable when the policy fails. Distinguish quota failures from other errors.
- Likely files: iqair_provider.py, school_dashboard.py, tests/test_iqair_provider.py.
- Dependencies: confirm provider response fields and agreed location policy.
- Outcome and acceptance: Kathmandu, Pokhara and Biratnagar can be checked against the policy; an overseas or distant result is withheld with an explanation.
- Tests: mocked matching, mismatched, missing coordinates, rate limit and timeout responses.
- Complexity: Medium.

## 2. Verify data rights and actual plan

- Objective: establish what AIRWISE may display and retain.
- Requirements: record account entitlements, attribution and redistribution terms without recording credentials.
- Likely files: research/IQAIR_COVERAGE_REPORT.md, docs/IQAIR_SETUP.md.
- Dependencies: IQAir account terms or written confirmation.
- Outcome and acceptance: documented scope for public display, caching, history and commercial use.
- Tests: review displayed attribution against confirmed requirements.
- Complexity: Low to Medium.

## 3. Strengthen CAMS validation and coverage

- Objective: make regional reference charts reliable during incomplete responses.
- Requirements: check finite values, time ordering and expected time coverage; preserve missing hours; label model valid time.
- Likely files: app.py, school_dashboard.py, new focused tests.
- Dependencies: Open-Meteo response specification.
- Outcome and acceptance: invalid values are withheld and missing periods remain visible.
- Tests: malformed arrays, missing units, non-finite values and gaps.
- Complexity: Medium.

## 4. Connect verified school evidence and review

- Objective: support staff review without deriving school conditions from city AQI or CAMS.
- Requirements: independently verify station association, source, units, averaging period and age; obtain an approved action policy. Persist review records only with an agreed retention workflow.
- Likely files: decision_support.py, school_dashboard.py, backend schemas and services.
- Dependencies: school partners, local evidence and approved policy.
- Outcome and acceptance: missing or unverified evidence yields an informational state; staff retain authority.
- Tests: stale, future, mismatched and verified evidence, plus review persistence.
- Complexity: High.

## 5. Evaluate anomaly methods

- Objective: determine whether review prompts add useful information.
- Requirements: collect permitted historical measurements, document gaps, compare rolling median/MAD with a later Isolation Forest experiment on a held-out period.
- Likely files: backend/app/services/anomaly.py, evaluation tests and research notes.
- Dependencies: representative history and reviewed anomaly labels.
- Outcome and acceptance: report false positives, false negatives where labels permit, and limitations before enabling alerts.
- Tests: missing data, flat baselines, time ordering and evaluation split.
- Complexity: High.
