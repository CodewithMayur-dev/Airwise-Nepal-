# Proposed system architecture

## Scope

Use Python, Streamlit, Pandas and Plotly for a small prototype. Scikit-learn is reserved for a later, evaluated anomaly experiment. No application implementation has started.

## Components

| Component | Responsibility |
| --- | --- |
| Source adapters | Read documented, approved sources and retain provenance and retrieval time. |
| Normalization | Convert documented units, standardize timestamps and flag missing or duplicate records. |
| Data store | Keep bounded local snapshots and metadata only where terms permit. Begin with files. |
| Analysis | Use Pandas for comparable time intervals, coverage and summaries. |
| Interface | Streamlit location and time selectors, source labels and Plotly charts. |
| Optional analysis | Later evaluate scikit-learn scores against simple baselines with analyst review. |

Flow from source adapters through normalization and approved snapshots to analysis and the interface. Keep source-specific fields at the adapter boundary and preserve original references for traceability.

## Data contract

Each record should carry source, station or grid identifier, coordinates, pollutant, value, unit, observation or valid time, retrieval time, averaging period, data kind and quality flags. Include forecast issue time and model when available. Unknown fields remain unknown. Store time in UTC and display Nepal local time with a zone label.

## Source selection

Evaluate OpenAQ for observations after checking Nepal coverage and provider terms. Use Open-Meteo only as a clearly labeled model layer if terms permit. Seek documented access from KMC or the national department separately. IQAir is an alternative subject to plan and reuse review. See [technical analysis](../research/technical-analysis.md).

## Reliability and risks

- Mark stale and missing data. Use bounded retries and cached approved snapshots with visible timestamps when a provider is unavailable.
- Record units, averaging periods and source changes. Reject incompatible comparisons and show coverage.
- Model grid resolution cannot support neighborhood precision. Avoid merging estimates and observations into one series.
- Review licensing, attribution and request limits before enabling a source. A public webpage does not establish reuse rights.
- Sensor bias and calibration can mimic spikes. Treat anomaly scores as review prompts, not evidence of a cause.

Keep modules separate by responsibility. Add a database or service only if measured volume, concurrency or deployment needs justify it.
