# Opportunity analysis

## Evidence and hypotheses

KMC already provides local AQI and cautions, [IQAir](https://www.iqair.com/sg/support/knowledge-base/how-can-i-access-historical-data-on-the-iqair-platform) provides history, and [OpenAQ](https://docs.openaq.org/resources/measurements) exposes measured values and aggregates. A generic map or history chart alone is unlikely to differentiate AIRWISE. The opportunity is a hypothesis that clearer provenance and Nepal specific comparisons help residents and researchers interpret available data.

| Opportunity | User problem hypothesis | Data and feasibility | Decision |
| --- | --- | --- | --- |
| Source and freshness | Readers cannot judge whether a value is current or measured | Metadata varies, but labels can show unknowns | MVP first |
| PM trends and comparisons | Readers want to compare places over the same period | Requires compatible measurements and adequate coverage | MVP second |
| Plain language explanation | Readers need to understand units and categories | Curated text and published definitions are feasible | MVP third |
| Nepal context | Local users may need Nepali language and locally relevant locations | Validate with users and local partners | Research alongside MVP |
| Anomaly detection | Analysts may need help finding unusual changes | Needs consistent history, review labels and baseline comparison | Defer |
| Forecast maps | Users may want outlooks | [CAMS via Open-Meteo](https://open-meteo.com/en/docs/air-quality-api) is coarse for local variation | Optional, labeled model layer |

## Reconciliation

The municipal site describes real time information, but a calibration notice shows why freshness cannot be assumed. OpenAQ's measurements and Open-Meteo's forecasts answer different questions. IQAir's public display does not establish free API rights. No evidence here establishes a market gap or user demand. Interview residents and environmental analysts before expanding scope.

Environmental impact is indirect and unmeasured. Evaluate whether users correctly interpret source and age, and whether analysts can reproduce comparisons. Avoid claiming reduced exposure or health benefits without evidence.
