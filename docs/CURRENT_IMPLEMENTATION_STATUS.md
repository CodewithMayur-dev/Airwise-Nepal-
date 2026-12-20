# Current implementation status

Verification refers to the 20 December 2026 audit. Automated tests establish tested behavior, not production readiness.

| Feature | Status | Evidence or limitation |
| --- | --- | --- |
| Streamlit dashboard | IMPLEMENTED AND VERIFIED | Running dashboard inspected. |
| IQAir current city AQI | IMPLEMENTED AND VERIFIED | Three Nepal city results returned; Lumbini result withheld. See coverage report. |
| Exact locality validation | PARTIALLY IMPLEMENTED | Country checked, city shown, distance not checked. |
| IQAir history and concentrations | NOT IMPLEMENTED | No IQAir history or concentration retrieval. |
| CAMS PM2.5 and PM10 trends | IMPLEMENTED BUT NEEDS VALIDATION | Regional charts and latest values implemented; live overview returned model values. Full series coverage not independently checked. |
| Regional comparisons | IMPLEMENTED BUT NEEDS VALIDATION | Chart supports up to two additional regions. |
| FastAPI routes | IMPLEMENTED AND VERIFIED | Health, stations and series returned HTTP 200; API tests passed. |
| SQLite persistence | IMPLEMENTED BUT NEEDS VALIDATION | SQLAlchemy schema and upserts tested in memory. Restart persistence not independently checked. |
| OpenAQ ingestion | PARTIALLY IMPLEMENTED | Adapter exists; real Nepal station association and live ingestion unverified. |
| School evidence assessment | PARTIALLY IMPLEMENTED | Validation function exists; dashboard calls it with no evidence. |
| School communication and review | PARTIALLY IMPLEMENTED | Informational draft and session JSON export exist. Durable approvals are absent. |
| Rolling anomaly scoring | IMPLEMENTED BUT NEEDS VALIDATION | Backend median/MAD function exists. No evaluated real-data performance. |
| Trained ML model | NOT IMPLEMENTED | No trained model found. |
| Evaluated anomaly detection | PLANNED | Requires representative data and independent evaluation. |

See [technical audit](../research/TECHNICAL_AUDIT.md) for test counts and limitations.
