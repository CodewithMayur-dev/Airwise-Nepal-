"""AIRWISE Nepal backend package.

Modules are separated by responsibility (see docs/SYSTEM_ARCHITECTURE.md):

- ``app.adapters``    source adapters; provenance stops at this boundary
- ``app.normalization`` unit / timestamp / quality-flag normalisation
- ``app.services``    analysis: coverage, explanation, ingest, anomaly
- ``app.routers``     FastAPI route handlers
- ``app.aqi``         documented AQI scales and the EPA NowCast algorithm
"""

__version__ = "0.1.0"
