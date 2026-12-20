# IQAir coverage report

## Live dashboard check

On 20 December 2026, the running Streamlit dashboard was checked by selecting each configured region. The app used its configured IQAir key. No credential is recorded here.

| Requested region | Status | Evidence |
| --- | --- | --- |
| Kathmandu | VERIFIED AVAILABLE | Returned Kathmandu, Nepal with a US AQI and update time. |
| Pokhara | VERIFIED AVAILABLE | Returned Pokhara, Nepal with a US AQI and update time. |
| Biratnagar | VERIFIED AVAILABLE | Returned Biratnagar, Nepal with a US AQI and update time. |
| Lumbini | VERIFIED UNAVAILABLE | The nearest-city response was outside Nepal and the UI withheld it. No Nepal result was verified for this request. |

The first three results showed an IQAir update of 06:00 UTC on the check date. Availability means a city result was returned for that request. It does not establish a local monitor, school coverage, future availability or a measured rather than modeled source. The Lumbini result does not prove that no monitoring exists there. The returned foreign city and its distance were not recorded by the UI.

## Integration limits

The endpoint is nearest_city with latitude and longitude. The UI checks country and displays the returned city. It does not enforce a maximum distance or require an exact city match. A result for another Nepal city could be displayed under the selected region. The current app does not request IQAir station history or concentrations.

IQAir lists city AQI and weather for Community, with 5 requests/minute, 500/day and 10,000/month. Startup lists station data and concentrations. Enterprise lists forecast and 48-hour history. These are published plan descriptions. The account's precise plan and reuse rights were not independently verified.

Sources: [API documentation](https://api-docs.iqair.com/), [plans](https://www.iqair.com/air-quality-monitors/api), [data sources](https://www.iqair.com/gb/support/knowledge-base/where-does-airvisual-get-its-air-quality-data-from), [attribution](https://www.iqair.com/support-articles/air-quality/data-attribution), [terms](https://www.iqair.com/legal/terms-conditions).
