# IQAir setup

IQAir is AIRWISE Nepal's primary provider for current city AQI. Open-Meteo / CAMS remains a separate regional reference for particulate concentration trends. Neither source establishes school-level conditions.

1. Create an API key in the [IQAir dashboard](https://dashboard.iqair.com/) under Air Quality API.
2. Stop Streamlit with Ctrl+C. In the same PowerShell window, set the key and restart.

```powershell
$env:IQAIR_API_KEY = Read-Host 'Enter IQAir API key'
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The environment variable applies to this PowerShell session. Keep the key out of source files and shared logs.

The Overview shows the nearest IQAir city US AQI and its update time. The city may differ from the selected region. IQAir's city endpoint does not establish school-level measurements. Availability depends on the key, plan and coverage. The dashboard retains Open-Meteo/CAMS regional PM concentration charts separately. AQI cannot be substituted for concentration values.

The Community plan lists city AQI and weather. Concentrations and historical access depend on paid plans. Check your plan's terms and attribution requirements before redistribution. This integration caches successful responses for one hour to reduce requests.

Sources: [IQAir API plans](https://www.iqair.com/air-quality-monitors/api), [AirVisual API documentation](https://api-docs.iqair.com/), [IQAir data sources](https://www.iqair.com/gb/support/knowledge-base/where-does-airvisual-get-its-air-quality-data-from).
