"""AIRWISE Nepal air quality explorer."""

import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(page_title="AIRWISE Nepal", page_icon="🌏", layout="wide")

LOCATIONS = {
    "Kathmandu": (27.7172, 85.3240),
    "Pokhara": (28.2096, 83.9856),
    "Biratnagar": (26.4525, 87.2718),
    "Lumbini": (27.4842, 83.2760),
}
POLLUTANTS = {"PM2.5": "pm2_5", "PM10": "pm10"}


@st.cache_data(ttl=1800)
def load_air_quality(latitude, longitude):
    """Fetch hourly CAMS model estimates through Open-Meteo."""
    params = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "pm2_5,pm10",
        "past_days": 7,
        "forecast_days": 1,
        "timezone": "Asia/Kathmandu",
        "domains": "cams_global",
    })
    with urlopen(
        "https://air-quality-api.open-meteo.com/v1/air-quality?" + params,
        timeout=20,
    ) as response:
        data = json.load(response)
    hourly = pd.DataFrame(data["hourly"])
    hourly["time"] = pd.to_datetime(hourly["time"])
    return hourly, data["hourly_units"]


from school_dashboard import render_dashboard

render_dashboard(load_air_quality, LOCATIONS, POLLUTANTS)
