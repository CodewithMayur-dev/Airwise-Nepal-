# Feature and workflow comparison

Evidence is from the [KMC dashboard](https://kathmandu.gov.np/en/air-quality-monitoring), [IQAir platform](https://www.iqair.com/au/commercial-air-quality-monitors/airvisual-platform), [IQAir history guide](https://www.iqair.com/sg/support/knowledge-base/how-can-i-access-historical-data-on-the-iqair-platform), [OpenAQ Explorer guide](https://explore.openaq.org/getting-started) and [Open-Meteo guide](https://open-meteo.com/en/docs/air-quality-api). A feature marked unknown was not established in the reviewed material.

| Product | Main workflow | Data presentation | Public integration | Limitation |
| --- | --- | --- | --- | --- |
| KMC | Scan local AQI and notices | Location table, category guide and caution text | No documented public API found | Research access points to department contact |
| IQAir | Find a place, inspect current and historical data | Map, graphs and category descriptions | Key and plan dependent API | Terms and coverage need checking |
| OpenAQ | Search map, select monitor, open details | Station readings and patterns | Documented v3 API | Incomplete coverage and varying providers |
| Open-Meteo | Choose coordinates and variables in documentation | Hourly model estimates and forecasts | Documented forecast API | Global grid is coarse for neighborhood comparisons |
 
 
## Interface lessons

KMC demonstrates local language context and municipal notices. IQAir's history guide describes pollutant and time selection. OpenAQ makes monitor selection explicit. Open-Meteo makes the request parameters visible. These findings come from published pages and guides, not a usability study. Keyboard access, mobile behavior and assistive technology support remain unverified.

AIRWISE should test a small location selector, a timestamp and source beside each value, and a chart with units and gaps. Do not imply that a model grid cell is a local monitor.
