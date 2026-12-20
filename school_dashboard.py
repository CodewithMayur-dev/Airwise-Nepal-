"""School dashboard with IQAir city AQI and regional model references."""

from datetime import datetime, timezone
import json
import os
from urllib.error import URLError

import pandas as pd
import plotly.express as px
import streamlit as st

from decision_support import advisory_text, assess_school_evidence
from backend_client import get_json, measured_series
from iqair_provider import IQAirError, fetch_city_aqi, validate_location
from dashboard_style import apply_dashboard_style, render_hero

WHO_GUIDELINES = "https://www.who.int/publications/b/59593"
SOURCE = "https://open-meteo.com/en/docs/air-quality-api"
# No distance tolerance has been approved for the configured reference points.
IQAIR_APPROVED_TOLERANCE_KM = None


@st.cache_data(ttl=3600, max_entries=32)
def cached_iqair(latitude, longitude, api_key):
    return fetch_city_aqi(latitude, longitude, api_key)


def render_iqair(location, locations):
    api_key = os.environ.get("IQAIR_API_KEY", "").strip()
    if not api_key:
        st.info("Set IQAIR_API_KEY before starting Streamlit to enable IQAir city data.")
        st.markdown("[Get an IQAir API key](https://dashboard.iqair.com/)")
    else:
        try:
                with st.spinner("Loading IQAir city information…"):
                    city_data = cached_iqair(*locations[location], api_key)
            validation = validate_location(location, locations[location], city_data,
                                         IQAIR_APPROVED_TOLERANCE_KM)
            if validation["status"] not in ("valid_match", "distance_unverified"):
                st.warning(f'IQAir location unverified. {validation["explanation"]} AQI omitted.')
            else:
                if validation["status"] != "valid_match":
                    st.warning("City result is provisional. Geographic tolerance has not been approved.")
                left.metric("US AQI · returned IQAir city", f'{city_data["aqi_us"]:g}')
                st.write(f'Returned city: {city_data["city"]}, {city_data["country"]}')
                st.caption(f'Requested region: {location} · Distance from configured point: '
                           f'{validation["distance_km"]:.1f} km · {validation["status"]}')
                timestamp = city_data["timestamp"]
                st.write(f'IQAir update: {timestamp.astimezone(timezone.utc):%d %b %Y %H:%M} UTC')
                if datetime.now(timezone.utc) - timestamp > pd.Timedelta(hours=3):
                    st.warning("IQAir's reported update is over three hours old.")
                st.caption("Source: IQAir / AirVisual. City AQI, not a school measurement. "
                           "The city endpoint does not establish measurement provenance. "
                           "US AQI is an index, not a concentration.")
        except IQAirError as error:
            st.warning(str(error))


def render_dashboard(load_air_quality, locations, pollutants):
    apply_dashboard_style()
    render_hero()

    with st.sidebar:
        st.markdown("## AIRWISE Nepal")
        st.caption("School Air Action Assistant")
        st.divider()
        st.header("Workspace settings")
        school_name = st.text_input("School name (optional)", placeholder="Enter school name")
        location = st.selectbox("Region for school planning", list(locations))
        st.caption("Regional trend controls")
        pollutant = st.selectbox("Pollutant", list(pollutants))
        days = st.slider("Recent days", 1, 7, 3)
        comparisons = st.multiselect("Compare regions", [n for n in locations if n != location],
                                    max_selections=2)
        st.divider()
        use_backend = st.checkbox("Review observations from local backend")

    now = pd.Timestamp.now(tz="Asia/Kathmandu").tz_localize(None)
    frames = []
    for name in [location, *comparisons]:
        try:
            hourly, units = load_air_quality(*locations[name])
            if any(units.get(field) not in ("μg/m³", "µg/m³") for field in pollutants.values()):
                raise ValueError("Unexpected units")
            frame = hourly[["time", *pollutants.values()]].copy()
            frame["time"] = pd.to_datetime(frame["time"])
            for field in pollutants.values():
                frame[field] = pd.to_numeric(frame[field], errors="coerce")
                frame.loc[frame[field] < 0, field] = float("nan")
            frame = frame.drop_duplicates("time").sort_values("time")
            frame = frame[frame["time"] <= now]
            frame["location"] = name
            frames.append(frame)
        except (URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
            st.warning(f"Could not load valid estimates for {name}.")

    data = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(
        columns=["time", *pollutants.values(), "location"])
    primary = data[data["location"] == location].sort_values("time")
    field = pollutants[pollutant]
    available = primary.dropna(subset=[field])
    overview, analysis, school, transparency, ai = st.tabs(
        ["Overview", "Air Quality Analysis", "School Action Centre", "Data Transparency", "Intelligence"])

    with overview:
        st.caption("LOCATION OVERVIEW")
        st.subheader(location)
        st.caption("City AQI and regional particulate estimates use different data sources.")
        left, right = st.columns(2)
        with left:
            st.markdown("#### IQAir · City AQI")
        with left:
            render_iqair(location, locations)
        with right:
            st.markdown("#### Regional reference · Open-Meteo / CAMS")
            if available.empty:
                st.warning("No valid estimate is available for the selected region.")
            else:
                latest = available.iloc[-1]
                metric_a, metric_b = st.columns(2)
                for column, (label, key) in zip((metric_a, metric_b), pollutants.items()):
                    values = primary.dropna(subset=[key])
                    column.metric(f"{label} · regional estimate",
                                  f"{values.iloc[-1][key]:.1f} µg/m³" if not values.empty else "Unavailable")
                st.write(f"Model valid time: {latest['time']:%d %b %Y %H:%M} Nepal time")
                age = now - latest["time"]
                if age > pd.Timedelta(hours=2):
                    st.warning("Latest model valid time is over two hours old.")
            st.caption(f"Source: [Open-Meteo / CAMS]({SOURCE}) · Modeled estimates · Approx. 45 km grid")

    with analysis:
        st.subheader("Regional CAMS historical trends")
        st.caption("These charts use Open-Meteo / CAMS estimates. IQAir city history is not connected.")
        start = now.normalize() - pd.Timedelta(days=days - 1)
        chart = data[data["time"] >= start].sort_values("time")
        if chart.empty:
            st.info("No data available for this period.")
        else:
            fig = px.line(chart, x="time", y=field, color="location",
                          color_discrete_sequence=["#216047", "#a16b37", "#527c9b"],
                          labels={"time": "Nepal time", field: f"{pollutant} (µg/m³)",
                                  "location": "Region"})
            fig.update_traces(connectgaps=False, line={"width": 3},
                              hovertemplate="%{x}<br>%{y:.1f} µg/m³<extra>%{fullData.name}</extra>")
            fig.update_layout(template="plotly_white", paper_bgcolor="#ffffff",
                              plot_bgcolor="#ffffff", margin=dict(l=20, r=20, t=25, b=20),
                              legend=dict(orientation="h", y=1.12), hovermode="x unified")
            st.plotly_chart(fig, width="stretch")
            st.write("Valid values in returned rows", f"{chart[field].notna().sum()} / {len(chart)}")
            st.caption("Missing rows may also occur. This count does not verify full hourly coverage.")
            with st.expander("View data"):
                st.dataframe(chart, width="stretch")
        st.markdown(f"[WHO air quality guidelines]({WHO_GUIDELINES})")

    with school:
        st.subheader("School Action Centre")
        st.caption("Staff workspace · Review context, plan a discussion and prepare a communication draft.")
        if school_name.strip():
            st.write(f"Planning workspace for {school_name.strip()} in {location}.")
        status, reason = assess_school_evidence(None, datetime.now(timezone.utc))
        st.warning(f"School decision support: {status}. {reason}")
        st.write("For outdoor activity planning, consult your school's established procedures "
                 "and relevant local authorities. AIRWISE cannot determine school conditions "
                 "from these regional estimates.")
        st.markdown(f"[WHO guideline reference]({WHO_GUIDELINES})")
        st.markdown("#### 01 · Activity planning checklist")
        st.checkbox("Review the school's outdoor activity schedule")
        st.checkbox("Consult the school's established procedures")
        st.checkbox("Confirm local information with the responsible staff member")
        st.caption("Checklist items are planning prompts. They do not determine whether an activity is safe.")
        st.markdown("#### 02 · Communication draft")
        st.caption("Review before sharing with parents or teachers.")
        st.text_area("Informational advisory", advisory_text(location))
        if use_backend:
            st.markdown("#### 03 · Review backend observations")
            try:
                stations = get_json("stations")
                names = {s["key"]: s["name"] for s in stations}
                if not names:
                    st.info("No stations are registered in the backend.")
                else:
                    station = st.selectbox("Registered location", list(names),
                                           format_func=lambda key: names[key])
                    result = measured_series(station, {"pm2_5": "pm25", "pm10": "pm10"}[field], hours=72)
                    points = [p for p in result["points"] if p.get("value") is not None]
                    if not points:
                        st.info("No measured observations available for this location.")
                    else:
                        latest = max(points, key=lambda p: p["time_utc"])
                        st.write(f"Latest reported value: {latest['value']} {latest['unit']}")
                        st.write(f"Source: {latest['source_key']} · Time: {latest['time_utc']}")
                        st.caption(f"Returned coverage: {result['coverage_ratio']:.0%}. "
                                   "School association and quality require independent verification.")
                        st.dataframe(points, width="stretch")
                        rationale = st.text_area("Staff review notes")
                        if st.button("Prepare review record", disabled=not rationale.strip()):
                            record = {"school": school_name, "region": location,
                                      "station": station, "evidence": latest,
                                      "reviewed_at_utc": datetime.now(timezone.utc).isoformat(),
                                      "notes": rationale, "status": "staff_review_draft"}
                            st.session_state["review_record"] = record
            except (URLError, OSError, ValueError, KeyError, TypeError):
                st.warning("Backend observations are unavailable. Start the local API on port 8000.")
            if "review_record" in st.session_state:
                st.download_button("Download review draft",
                                   json.dumps(st.session_state["review_record"], indent=2),
                                   "airwise-review.json", "application/json")

    with transparency:
        st.subheader("Data transparency")
        st.write("AIRWISE combines distinct sources. Coverage at a school has not been verified.")
        st.markdown("#### IQAir")
        st.write("City-level US AQI · Nearest-city endpoint · Geographic matching remains provisional "
                 "until a distance policy is approved. Measurement provenance is not established here.")
        st.markdown("#### Open-Meteo / CAMS")
        st.write("Regional modeled PM2.5 and PM10 concentrations · Approximately 45 km global grid. "
                 "The model valid time is shown in Overview.")
        st.markdown(f"[Open-Meteo documentation]({SOURCE})")
        st.caption("Missing values are withheld. City AQI and particulate concentrations are not interchangeable.")

    with ai:
        st.subheader("Intelligence roadmap")
        st.info("No AI model is trained or active.")
        st.write("A future experiment can compare a rolling baseline with Isolation Forest "
                 "on quality checked historical measurements. Review false positives with "
                 "analysts before enabling alerts.")
        st.write("Required evidence includes consistent timestamps, sufficient history, "
                 "source metadata and a separate evaluation period.")
