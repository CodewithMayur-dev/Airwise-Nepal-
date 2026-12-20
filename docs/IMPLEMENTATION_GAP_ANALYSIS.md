# Implementation gap analysis

## Scope

Read app.py, decision_support.py and school_dashboard.py. This audit covers product behavior and data handling. Findings refer to the current local files. No application changes were made during this audit.

## Current behavior

| Component | Implemented | Gap |
| --- | --- | --- |
| app.py | Cached Open-Meteo requests for four regions, PM2.5 and PM10, Nepal timestamps | Requests CAMS estimates only. No measured source adapter, retrieval time or model run metadata. Response shape is assumed before conversion. |
| school_dashboard.py | Overview, regional trends and comparisons, school name, checklist, editable notice, future AI explanation | School name is a text label. No school location verification, policy, saved decision, approval or persistent record. |
| decision_support.py | Evidence structure, checks for measured kind, local and quality flags, time, units and 24 hour interval | The dashboard always passes None. No verified evidence is connected. A passing record still requires policy review. |

The evidence gate is unused for actual measurement records. Its verification flags are caller assertions. The two hour age limit is a prototype assumption and must be reviewed with the school. The notice generator is a fixed template and does not record a decision or approval.

## Technical and validation gaps

- The chart counts valid returned rows but does not detect missing timestamps. Plotly may connect across absent hours. Compute expected intervals per location and show gaps explicitly.
- Invalid negative values become missing, but infinite values and implausible values need handling. Verify the returned timezone, units and timestamps before display.
- Model valid time is not model issue time or sensor observation time. The age warning uses valid time and cannot establish forecast freshness. Track retrieval time and model run metadata when available.
- Errors show a generic warning. If all requests fail, the UI should explain the empty state consistently. The school notice remains generic even when no data loads.
- The evidence gate checks timestamps and a 24 hour interval but does not check interval completeness or provenance. It labels future timestamps as stale. Validate period boundaries and source records before accepting measurements.
- No approved policy mapping exists. Avoid interpreting WHO guideline values as school action thresholds. Review the [WHO guidance](https://www.who.int/publications/b/59593) and [Nepal Department of Environment FAQ](https://doenv.gov.np/faq/) with qualified local policy owners.
- Streamlit state is not durable. The checklist and notice cannot serve as a reviewed decision history. Define a minimal record and retention agreement before persistence.

## Test coverage

The existing test file covers the model gate, unverified inputs, freshness, policy review and advisory wording. It does not cover provider failures, missing intervals, invalid API payloads, stale model display, chart comparisons, school workflow or persistence. Earlier checks passed five unit tests, compilation and a Streamlit smoke check. Those results do not verify the proposed workflow or current live data access.

## Sequence

1. Validate the workflow with school staff and confirm a local data agreement. Record evidence and decisions manually during discovery.
2. Add a measured data adapter with provenance and quality checks for one verified school. Keep model data separately labeled.
3. Add complete interval and freshness checks with tests for missing, stale and future records. Agree on a school policy with its owner before implementing action rules.
4. Add a reviewed decision record and editable communication export with explicit approval and retention rules. Evaluate against the existing school process.
5. Consider anomaly scoring only after reviewing historical coverage and establishing a baseline. No trained model is active.
