# School data and guidance

## Sources

The [WHO 2021 guidelines](https://www.who.int/publications/b/59593) give 24 hour guideline levels of 15 µg/m³ for PM2.5 and 45 µg/m³ for PM10. These are population guidance levels, with the short term values specified at the 99th percentile of daily averages. They do not prescribe individual school activity decisions. See the [guideline table](https://www.ncbi.nlm.nih.gov/books/NBK574582/table/fm-ch1.tab1/).

The [Nepal Department of Environment FAQ](https://doenv.gov.np/faq/) describes 24 hour national standards of 40 µg/m³ for PM2.5 and 120 µg/m³ for PM10. Confirm the latest gazetted standard and applicable interpretation with the department before using it in an operational policy.

Hourly model values cannot be compared directly with 24 hour guidelines. The prototype does not issue activity decisions or calculate an AQI from these values.

## Local monitoring

The [AQI Nepal project](https://aqinepal.gdlabs.org.np/about/) describes PM2.5 monitoring in 39 selected schools, led by Green Decision Labs with Clean Up Nepal. [Clean Up Nepal](https://www.cleanupnepal.org.np/epic) describes the school monitoring initiative. These descriptions establish a relevant initiative. They do not establish a public API, current station uptime, school matching, PM10 coverage or redistribution permission.

[OpenAQ locations](https://docs.openaq.org/resources/locations) document station metadata and [measurements](https://docs.openaq.org/resources/measurements) document sensor data and aggregation. Its [quick start](https://docs.openaq.org/using-the-api/quick-start) requires a key. A public example of a Kathmandu station was reported in a [2024 walkthrough](https://www.youtube.com/watch?v=KsXxkhu2N84). Current school coverage and rights were not verified. Check provider licenses and timestamps before integration.

The [Kathmandu municipal dashboard](https://kathmandu.gov.np/en/air-quality-monitoring) directs researchers to its Environment Management Department. A public integration contract was not established. Contact the relevant owners for permission, station metadata, quality records and data access.

## Decision rules

The current app uses [Open-Meteo CAMS estimates](https://open-meteo.com/en/docs/air-quality-api) on a global grid of approximately 45 km. The school action centre therefore reports insufficient local evidence and provides a draft informational notice for staff review.

The evidence gate in decision_support.py rejects unverified, stale, future dated or incompatible records. Its two hour freshness window is a prototype assumption requiring policy review. Even a passing record requires an approved school action policy. No operational action thresholds are implemented.

## Future evaluation

Confirm school location matching, calibration, averaging method, completeness, publication delay and rights with data owners. Obtain an approved local policy before translating verified measurements into activity actions. For anomaly detection compare a rolling baseline against Isolation Forest using separate time periods and analyst review of false positives.
