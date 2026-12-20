# Product requirements

## Purpose

AIRWISE Nepal should help people interpret air-quality information for selected Nepal locations. The initial audience hypothesis is residents seeking context and environmental analysts comparing records. Validate these needs with local interviews before expanding scope.

## MVP

1. **Source and freshness** — Each displayed value identifies its source, measured or modeled status, unit, time and averaging period where known. Show unavailable or stale data explicitly.
2. **Particulate trends** — Select a supported location, pollutant and time range. Plot PM2.5 and PM10 when available. Compare locations only for compatible periods and sources, with missing data and coverage visible.
3. **Explanations** — Explain units, chart gaps and any displayed AQI scale in plain language. Link to the scale and relevant guidance. Review wording with local users, including Nepali language needs.

These priorities follow the evidence in [recommendations](../research/airwise-recommendations.md). They remain subject to data access and user validation.

## Acceptance criteria

- A reader can identify the source, data kind and last observation time or see that they are unknown.
- Charts label units and time zone, preserve missing intervals and explain incompatible comparisons.
- A reader can distinguish an AQI category from a concentration and locate its documented definition.
- If no approved data is available, show an empty state with the reason rather than a fabricated value.

## Deferred scope

Automated alerts, national coverage claims, forecasts as a default view and machine learning are outside the initial scope. Consider anomaly scoring only when enough consistent history and an analyst review process exist. No individual health predictions or claims of pollution causation.

## Validation

Ask residents to interpret a reading and analysts to reproduce a comparison. Record comprehension errors, missing locations and language preferences. Review source rights and data coverage before release. No impact on health or emissions has been demonstrated.
