# Technical audit

## Scope and evidence

Read the dashboard, provider adapters, decision logic, backend routes, persistence models, services, tests, requirements and project documentation. Ran the dashboard and backend test suites separately. Checked live dashboard results for the four locations and read the running local API. No application code or tests were changed.

This is a functional and data assessment. A cybersecurity review was not performed.

## Architecture

Streamlit calls IQAir directly for nearest-city US AQI and Open-Meteo directly for CAMS particulate series. These paths bypass FastAPI. The optional school review view calls the local FastAPI service, which reads SQLAlchemy tables in SQLite by default. Its OpenAQ and Open-Meteo ingestion adapters are separate from the dashboard's IQAir integration. IQAir history is not stored by this application.

## IQAir

The provider uses the HTTPS v2 nearest_city endpoint with coordinates and an API key from the process environment. It sets a 20-second timeout, checks the response status and required fields, rejects negative or out-of-range AQI and future or timezone-naive timestamps, and reports a generic failure to the UI. It does not distinguish rate-limit errors from other provider failures or implement retry/backoff. Successful results are cached for 3,600 seconds per coordinate/key in Streamlit. The UI warns when the reported update is over three hours old. Cache expiry alone does not refresh an idle page.

The UI checks the returned country and shows the returned city. It does not validate city identity, distance or station provenance. A nearby-city result can be misleading for a different locality. See [live coverage](IQAIR_COVERAGE_REPORT.md).

The official plan page lists Community city AQI and weather with limits of 5 calls/minute, 500/day and 10,000/month. Startup lists station data and pollutant concentrations. Enterprise lists forecasts and 48-hour history. The app uses only city AQI. Account-specific entitlements and permission for the intended public or commercial redistribution remain unverified. IQAir's general terms restrict commercial exploitation without permission. Confirm API-specific terms and attribution with IQAir before publication.

Sources: [API documentation](https://api-docs.iqair.com/), [plans](https://www.iqair.com/air-quality-monitors/api), [attribution](https://www.iqair.com/support-articles/air-quality/data-attribution), [terms](https://www.iqair.com/legal/terms-conditions).

## CAMS

app.py requests pm2_5 and pm10 at the four configured coordinates, with cams_global, Asia/Kathmandu, seven past days and one forecast day. Cache TTL is 1,800 seconds and timeout is 20 seconds. The dashboard removes future timestamps, coerces values to numeric, drops negative values, checks units and shows missing values as gaps. It does not check full hourly coverage, reject positive infinity or verify the returned grid coordinates. A model valid time is not a measurement time or proof of model issue freshness. Comparisons use regional model values only.

Open-Meteo documents the global grid at approximately 45 km and the underlying global product as 3-hourly. Hourly API output does not establish hourly independent observations. The UI labels these as modeled estimates. Attribution links to Open-Meteo and names CAMS, but publication should verify the provider's full attribution requirements. The backend adapter separately requests UTC and marks retrieval time as forecast issue time without verifying the actual issue time.

Sources: [Air Quality API](https://open-meteo.com/en/docs/air-quality-api), [licence](https://open-meteo.com/en/license).

## Backend and database

Live GET health, stations and series returned HTTP 200. The station catalogue returned eight rows. These catalogue entries do not prove real monitoring stations. The test suite exercises API responses, in-memory persistence and duplicate normalization. The SQLite schema has a unique reading identity across station, source, pollutant, period and observation time. The repository upserts readings and records ingest runs. OpenAQ ingestion requires configured access and an explicitly matched provider location. Live OpenAQ ingestion was not verified.

The backend includes model and synthetic data paths. Normal startup does not seed synthetic readings by default. Demo endpoints can add them. Inspect data kind before using results. PM NowCast calculations use stored compatible hourly data, while gas AQI is withheld pending validation. The local API and dashboard use a hardcoded localhost address in the frontend. Persistence across a real process restart was not independently tested.

## School decision support

The dashboard calls assess_school_evidence with no evidence and therefore withholds a school-specific decision. The separate function checks measurement kind, local and quality flags, source, timezone, two-hour freshness, particulate units and a 24-hour averaging period. Even a passing record requires policy review. The optional backend view filters for measured series but does not feed verified evidence into that function. The checklist and advisory are informational. Review drafts live in the Streamlit session and can be downloaded as JSON. They are not durable approvals.

## AI readiness

No trained model, training dataset, evaluation or deployed ML inference was found. The dashboard states this. The backend contains an experimental rolling median/MAD scoring function using prior values and a minimum history of 12. It is not an evaluated ML model. Historical real measurements and labels must be validated before assessing false positives or false negatives. A statistical baseline is the first experiment. Isolation Forest is a later comparison if sufficient representative data exists.

## Risks and evidence gaps

- Nearest-city coverage can cross borders or differ from the selected locality.
- City AQI has no validated school association or concentration conversion in this app.
- Cached values and a static page can age without an automatic refresh.
- CAMS grid estimates cannot establish school-site conditions.
- The frontend's school evidence flow and durable review history are incomplete.
- Live provider entitlements, redistribution permission, real station mapping and restart persistence need further validation.
- README status text saying implementation has not started is outdated. Root requirements omit Requests because current frontend calls use urllib. Backend has separate requirements.

## Test results

Dashboard unittest: 9 passed, 0 failed, 0 skipped, 0 errors. Backend pytest: 43 passed, 0 failed, 0 skipped, 0 errors, 1 Starlette/AnyIO deprecation warning. Backend tests ran in a temporary Python 3.11 environment with the existing backend requirements. Initial attempts using the dashboard environment and global pytest failed at collection due to missing dependencies/import path. Those attempts are not test failures in the completed run.

Missing coverage includes live provider contract tests, returned-city distance and cross-border handling, rate-limit distinctions, malformed CAMS arrays and non-finite values, backend client failures, restart persistence, and end-to-end school evidence review.
