"""/explain — plain-language explanations, English and Nepali."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..aqi import VALID_POLLUTANTS
from ..db import get_db
from ..schemas import ExplanationOut
from ..services import aqi_service, explain, repository

router = APIRouter(tags=["explain"])


@router.get("/explain", response_model=ExplanationOut)
def explain_endpoint(
    station: str | None = Query(None, description="Station key; optional"),
    pollutant: str | None = Query(None, description="Pollutant key; optional"),
    lang: str = Query("en", description="en or ne"),
    aqi: int | None = Query(None, ge=0, le=500, description="Category guidance for an index value"),
    db: Session = Depends(get_db),
) -> ExplanationOut:
    lang = "ne" if lang.lower().startswith("ne") else "en"
    pollutant_key = pollutant if pollutant in VALID_POLLUTANTS else None

    payload = explain.explanation(pollutant_key, lang=lang)
    if pollutant_key:
        payload["scale"] = f"{payload['scale']} ({payload['pollutant_label']})"

    if aqi is not None:
        payload["guidance"] = explain.guidance_for(aqi, lang=lang)
    elif station:
        station_row = repository.get_station(db, station)
        if station_row and pollutant_key:
            result = aqi_service.latest_for_station(db, station_row, pollutant_key)
            payload["guidance"] = explain.guidance_for(result.get("aqi"), lang=lang)
            payload["staleness"] = explain.staleness_statement(result.get("provenance"), lang=lang)

    return ExplanationOut(station_key=station, pollutant=pollutant_key, lang=lang, explanation=payload)


@router.get("/explain/flags")
def flag_definitions(lang: str = Query("en")) -> dict:
    """What each machine quality flag means, in the reader's language."""
    definitions = {
        "stale": {
            "en": "The newest stored value is older than 8 hours.",
            "ne": "नयाँ मान ८ घण्टा भन्दा पुरानो छ।",
        },
        "negative_value": {
            "en": "A reported value below zero was rejected rather than clamped.",
            "ne": "शून्यभन्दा कम मान अस्वीकार गरिएको छ (शून्यमा फर्काइएको छैन)।",
        },
        "extreme_spike": {
            "en": "The value sits far from its neighbours; a prompt to review the sensor, not a conclusion.",
            "ne": "मान छिमेकी मानभन्दा धेरै फरक छ; समीक्षाका लागि सङ्केत मात्र, निष्कर्ष होइन।",
        },
        "unit_assumed": {
            "en": "The provider did not state a unit; the canonical unit was assumed and is flagged.",
            "ne": "प्रदायकले एकाइ दिएको थिएन; एकाइ अनुमान गरिएको छ र चिन्ह लगाइएको छ।",
        },
        "modeled": {
            "en": "Model estimate, not an instrument reading. Never merged with observations.",
            "ne": "मोडेल अनुमान हो, यन्त्रले नापेको मान होइन। रिडिङसँग कहिल्यै मिलाइँदैन।",
        },
        "missing": {
            "en": "No approved value was stored for this hour.",
            "ne": "यो घण्टाको कुनै स्वीकृत मान सुरक्षित थिएन।",
        },
    }
    key = "ne" if lang.lower().startswith("ne") else "en"
    return {name: text[key] for name, text in definitions.items()}
