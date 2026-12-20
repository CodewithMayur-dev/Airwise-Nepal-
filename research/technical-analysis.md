# Technical and data analysis

## Documented interfaces

| Source | Evidence and access | Constraints |
| --- | --- | --- |
| KMC | [Dashboard](https://kathmandu.gov.np/en/air-quality-monitoring) directs researchers to the Environment Management Department | No public API contract or redistribution terms verified. Request permission and formats before integration. |
| IQAir | [API offering](https://www.iqair.com/air-quality-monitors/api) and [API docs](https://api-docs.iqair.com/) | Key and plan dependent access. Confirm price, permitted use and Nepal coverage before choosing it. |
| OpenAQ | [v3 reference](https://docs.openaq.org/api), [quick start](https://docs.openaq.org/using-the-api/quick-start), [measurements](https://docs.openaq.org/resources/measurements) | API key required. Original reported values and hourly or daily aggregates are different resources. Check [rate limits](https://docs.openaq.org/using-the-api/rate-limits) and [terms](https://docs.openaq.org/about/terms). |
| Open-Meteo | [Air quality API](https://open-meteo.com/en/docs/air-quality-api) accepts coordinates and variables | CAMS estimates, not station observations. Global grid about 45 km; model resolution differs from output frequency. Credit CAMS and Open-Meteo and review [service terms](https://open-meteo.com/en/terms). |

The [Nepal Department of Environment](https://doenv.gov.np/category/air-quality-statistics/) publishes data notices and its [2024 report](https://doenv.gov.np/progressfiles/AQMS-Report-2024-1767241449.pdf) describes monitoring data for that reporting period. Historical reporting does not prove live API access. National and municipal sources must be assessed separately.

## Proposed data contract

Retain source, source record or station identifier, coordinates, pollutant, value, unit, observation time in UTC, retrieval time, averaging period, data kind and quality flags. For model output also retain model and forecast issue time if supplied. Preserve missing fields as unknown. Store original source references and applicable attribution. Display Nepal local time with a zone label.

## Comparability and quality

Use PM2.5 and PM10 concentrations in micrograms per cubic metre where documented. Never compare AQI values across unnamed scales or incompatible averaging periods. If displaying AQI, document the exact scale, version and averaging rules. [WHO guidelines](https://www.who.int/publications/b/59593) provide concentration guidance and are not an AQI conversion table.

Record missing hours, duplicates, stale readings and sensor changes. Do not fill gaps silently. Compare like periods and show coverage. Observations and modeled estimates must remain distinguishable even when displayed together. API availability, local sensor calibration and permitted storage remain unverified.

## Proposed technical approach

Use Python adapters for each approved source, Pandas for normalization and aggregation, Streamlit for the interface and Plotly for charts. Start with local files for a bounded prototype if storage rights permit. Add scikit-learn only after sufficient history and a useful evaluation set exist. This is a design proposal, with no claim about competitor implementation.
