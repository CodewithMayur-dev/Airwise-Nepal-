# AIRWISE backend

The FastAPI service provides source labeled observations, model estimates, coverage and explanations. Normal startup creates the catalogues without generating pollution readings. The catalogue contains example locations that have no verified provider association.

## Run locally

Use Python 3.11 in the backend folder.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000/docs for the API. Run the Streamlit app from the project root and enable **Review observations from local backend** in the sidebar.

## Data

Demo data are generated only through the explicit demo or seed endpoint. They are labeled synthetic and are excluded from the school observation view. The examples do not establish real stations or school locations.

OpenAQ ingestion requires an API key and an explicitly matched provider location ID on a registered station. No example station has a provider ID by default. Confirm location, sensor selection, source terms and attribution before registering a real station. The ingest endpoint skips ambiguous multiple sensors for the same pollutant. No school association is automatically verified.

Set `OPENAQ_API_KEY` in the backend's environment or `.env`. After checking the provider's location and reuse terms, register the actual location using:

```powershell
.\.venv\Scripts\python.exe -m app.register_station --location-id <ID> --key <LOCAL_KEY> --city <CITY> --reuse-note "<LICENSE_AND_ATTRIBUTION>"
```

Replace the placeholders with verified values. Then call `POST /api/v1/ingest/openaq` from the API documentation. Registration records the reuse note on the station. Review the provider's attribution before sharing any data.

Open-Meteo records remain modeled. The global grid is approximately 45 km and cannot establish school conditions. PM index calculation uses a 12 hour NowCast. Gas index calculation is withheld pending validation of unit conversions and reporting rules.

The school review draft is held in the current Streamlit session and can be downloaded as JSON. It is not a durable approval record. Staff must verify the source and school association independently.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
