# Nepal data availability

## Evidence inventory

| Source | Kind | Evidence | Remaining uncertainty |
| --- | --- | --- | --- |
| Nepal Department of Environment | Government observations | [2024 annual report](https://doenv.gov.np/progressfiles/AQMS-Report-2024-1767241449.pdf) analyzes particulate data from 16 stations across six provinces for 2024. It describes downloading CSV data from the national portal. | Historical report is public. Current machine access, station uptime, raw downloads and reuse terms require confirmation. |
| Kathmandu Metropolitan City | Municipal monitoring | [Dashboard](https://kathmandu.gov.np/en/air-quality-monitoring) publishes local AQI and directs researchers to the Environment Management Department. A calibration notice illustrates possible interruptions. | Public API contract and redistribution rights not established. Municipal and national networks may overlap. |
| AQI Nepal / GD Labs and Clean Up Nepal | Third party school sensors | [AQI Nepal](https://aqinepal.gdlabs.org.np/about/) describes 39 schools and one minute PM2.5 sampling. [Clean Up Nepal](https://www.cleanupnepal.org.np/epic) reports 40 sensors and OpenAQ integration for the project ending August 2026. | Schools and sensors are different counts. Neither count establishes active stations today. Verify site mapping, uptime, license, calibration and post-project continuity. PM10 coverage is unconfirmed. |
| OpenAQ | Aggregation of provider observations | [Locations](https://docs.openaq.org/resources/locations), [measurements](https://docs.openaq.org/resources/measurements) and [Explorer](https://explore.openaq.org/getting-started) document metadata, historical values and aggregates. A [Kathmandu embassy entry](https://explore.openaq.org/locations/3459) is a historical example and shows a reporting delay in the reviewed page. | No authenticated inventory or current school sensor match was verified. A historical listing is not a live feed. |
| Open-Meteo | Atmospheric model estimates | [Air quality API](https://open-meteo.com/en/docs/air-quality-api) documents CAMS global forecasts on a roughly 45 km grid with three hour native resolution and hourly output. | Grid estimates cannot establish conditions at a school. Nearby locations may share a cell. Output frequency is not sensor sampling frequency. |

## Access and rights

OpenAQ v3 requires a [key](https://docs.openaq.org/using-the-api/quick-start). The [terms](https://docs.openaq.org/about/terms) require attribution to OpenAQ and applicable original providers and place responsibility for provider terms on users. Inspect the [license metadata](https://docs.openaq.org/resources/licenses) for each record, including redistribution and commercial use. API availability does not grant blanket permission. Review [rate limits](https://docs.openaq.org/using-the-api/rate-limits) before collecting history.

The school project states that data were shared through OpenAQ. A usable school feed still needs a verified sensor identifier, location match, owner, license and recent timestamp. Obtain confirmation from the project partners. Do not infer a school identity from proximity alone. Confirm rights for storage, display and derived notices.

The national [data notice](https://doenv.gov.np/content/77/aqmsdata2024/) and report are publicly indexed. Raw file access and a documented live API were not confirmed. Historical reporting alone cannot establish present availability. Open-Meteo requires [attribution](https://open-meteo.com/en/docs/air-quality-api) to CAMS and Open-Meteo; review [service terms](https://open-meteo.com/en/terms) for the deployment.

## Quality checks before use

For each candidate site record the original owner, sensor type, coordinates and their precision, pollutant, units, averaging interval, observed time, retrieval time, license and quality flags. Check the latest timestamp and missing intervals over a sample period. Confirm whether values are raw, corrected or aggregated. A sensor reading is a direct measurement, while government and third party describe ownership, not measurement quality. Model output remains a separate category.

Start with one consenting school and one documented source. Validate calibration and representativeness with the provider. Until verified, show regional estimates only with their limits and withhold school action recommendations.
