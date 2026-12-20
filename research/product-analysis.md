# Product analysis

## Scope and evidence

Public product pages and documentation reviewed in December 2026. Findings describe published behavior. No proprietary internals, live API entitlements or Nepal station inventory were verified. The work covered product, interface, technical, data and gap perspectives. Proposed AIRWISE choices are hypotheses.

## Kathmandu Metropolitan City

**Verified:** The [municipal dashboard](https://kathmandu.gov.np/en/air-quality-monitoring) aims to inform residents, raise awareness and support policy. It presents location AQI values, a last-updated label, a category guide, warnings and notices. A visitor can scan locations and read the category explanation. The page directs researchers to the Environment Management Department for data. It also shows a notice about temporary suspension for sensor calibration.

**Unknown:** No public API contract or reuse license was established from the page. The [vendor case study](https://www.clarity.io/customer-stories/kathmandu-brings-air-quality-into-focus-with-first-citywide-air-quality-monitoring-network) describes a city monitoring deployment, but does not establish current uptime or a public integration. The displayed values are not a validated dataset.

## IQAir

**Verified:** The [AirVisual platform](https://www.iqair.com/au/commercial-air-quality-monitors/airvisual-platform) describes maps, current conditions, forecasts and historical views. Its [history guide](https://www.iqair.com/sg/support/knowledge-base/how-can-i-access-historical-data-on-the-iqair-platform) describes selecting a location and pollutant and viewing hourly or daily graphs. [IQAir's computation explanation](https://www.iqair.com/support-articles/air-quality/data-computation) identifies government reference stations and low-cost sensors and describes correction of some sensor readings. Its [API page](https://www.iqair.com/air-quality-monitors/api) describes a commercial offering with tier dependent access.

**Unknown:** Exact Nepal coverage, contractual reuse and availability of particular endpoints under a proposed plan require confirmation. Product descriptions are vendor statements.

## OpenAQ

**Verified:** [OpenAQ](https://docs.openaq.org/about/about) aggregates publicly available air measurements, including particulate matter. The [Explorer guide](https://explore.openaq.org/getting-started) describes searching a place, selecting a map point and opening details for latest readings and patterns. Downloads require an account and API key. The [v3 reference](https://docs.openaq.org/api) documents locations and sensor measurements.

**Unknown:** The catalogue is not a complete inventory of all monitors. Nepal coverage, recency and licensing must be checked per provider and location.

## Open-Meteo

**Verified:** The [air quality API guide](https://open-meteo.com/en/docs/air-quality-api) describes a coordinate based JSON forecast with hourly variables, including PM2.5 and PM10. Its documentation offers a parameter selector and URL preview. Values come from CAMS models. The documented global forecast grid is about 45 km, while the finer European grid does not cover Nepal.

**Unknown:** Local accuracy in Kathmandu's terrain was not evaluated. Model grid values cannot establish street level differences. Confirm usage terms for the intended deployment.
