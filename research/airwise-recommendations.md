# AIRWISE recommendations

## Three highest priorities

1. **Source and freshness labels.** Show whether a value is measured or modeled, its provider, timestamp, units and missing metadata. KMC's calibration notice and the distinction between [OpenAQ measurements](https://docs.openaq.org/resources/measurements) and [Open-Meteo forecasts](https://open-meteo.com/en/docs/air-quality-api) motivate this choice.
2. **Comparable PM trends.** Plot PM2.5 and PM10 where available and compare selected locations over the same interval. Show gaps and coverage. [IQAir history](https://www.iqair.com/sg/support/knowledge-base/how-can-i-access-historical-data-on-the-iqair-platform) and [OpenAQ aggregation](https://docs.openaq.org/resources/measurements) demonstrate relevant workflows, not Nepal coverage.
3. **Plain language explanations.** Explain units, index scale if used, and uncertainty with reviewed text. [WHO guidelines](https://www.who.int/publications/b/59593) and the [KMC category guide](https://kathmandu.gov.np/en/air-quality-monitoring) provide context. Avoid individual medical advice and unsupported causal claims.

## Decision gates

Confirm local station availability, historical completeness, license and storage rights before selecting an observation provider. If unavailable, use explicitly labeled model estimates or an approved sample dataset and narrow comparison claims. Seek KMC or Department of Environment clarification through their published channels as a future step.

Defer machine learning until a meaningful use case and sufficient history exist. [Isolation Forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html) can score unusual samples, but cannot determine whether a spike is pollution or a sensor fault. Compare against simple seasonal or rolling baselines and obtain analyst review before surfacing results.

## Principal risks

Coverage gaps, source changes, sensor bias, differing averaging periods, coarse model grids, API limits and uncertain reuse rights can undermine conclusions. Record these in the interface and data contract. A future pilot should measure comprehension and comparison accuracy with intended users.
