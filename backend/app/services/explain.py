"""Plain-language explanations, English and Nepali.

Wording rules from the product requirements:
- explain units, chart gaps and any AQI scale in plain language;
- link to the scale and its guidance;
- never claim a health outcome or a pollution cause;
- say when data is unavailable instead of hiding the gap.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Optional

from ..aqi import (
    CATEGORY_GUIDANCE_EN,
    CATEGORY_GUIDANCE_NE,
    POLLUTANT_LABEL,
    POLLUTANT_LABEL_NE,
    SCALE_NAME,
    SCALE_REFERENCE,
    category_from_aqi,
)
from .coverage import local_label

UNITS_EN = {
    "en": "PM2.5 and PM10 are reported in micrograms per cubic metre (µg/m³): the mass of particles in one cubic metre of air. "
    "A higher number means more particles, but the number itself is not a health verdict. "
    "Gases are reported in the unit stated beside the value and converted at 25 °C and 1013 hPa when needed.",
    "ne": "PM2.5 र PM10 लाई प्रति घनमिटर सूक्ष्म ग्राम (µg/m³) मा देखाइन्छ: एक घन मिटर हावामा भएका कणहरूको तौल। "
    "सङ्ख्या बढ्दा कण बढी भएको बुझिन्छ, तर त्यो सङ्ख्या आफैमा स्वास्थ्यको निर्णय होइन। "
    "ग्यासहरू विशेष एकाइमा देखाइन्छन् र आवश्यक परेमा २५ °C र १०१३ hPa मा रूपान्तरण गरिन्छ।",
}

AQI_VS_CONCENTRATION_EN = {
    "en": "The concentration is what the instrument or model reports. The index is a calculation: the concentration is placed "
    "inside a published breakpoint table and mapped to a category. Two readers can disagree about the category but not about "
    "the concentration, which is why both are always shown here.",
    "ne": "सान्द्रता (concentration) यन्त्र वा मोडेलले दिने मान हो। सूचकाङ्क (index) भने गणना हो: सान्द्रतालाई प्रकाशित "
    "ब्रेकपोइन्ट तालिकामा राखेर वर्गमा मिलाइन्छ। सान्द्रतामा विवाद हुँदैन, त्यसैले दुवै यहाँ देखाइन्छ।",
}

GAPS_EN = {
    "en": "A break in the line means no approved value was stored for that hour. Gaps are never filled by guessing, "
    "interpolating, or borrowing a nearby site's value. Missing intervals are listed so you can see how much of the "
    "period is actually covered.",
    "ne": "रेखामा खाली ठाउँ भन्नुको अर्थ त्यो घण्टाको कुनै स्वीकृत मान सुरक्षित भएको थिएन। खाली ठाउँ कहिल्यै अनुमान वा "
    "आसपासको स्थानको मानले भरिँदैन। अनुपलब्ध अवधि सूचीमा देखाइन्छ ताकि अवधिको कति हिस्सा वास्तवमा भरपूर छ भन्ने देखियोस्।",
}

SCALE_EN = {
    "en": f"The index shown is the {SCALE_NAME}, using published breakpoint tables for each pollutant. "
    "It is one of several scales in use, and Nepal does not currently publish a single official national index that all sites follow.",
    "ne": f"यहाँ देखाइएको सूचकाङ्क {SCALE_NAME} हो, जसले प्रकाशित ब्रेकपोइन्ट तालिका प्रयोग गर्छ। "
    "यो धेरै प्रचलित स्केलमध्ये एक मात्र हो र नेपालमा हरेक स्थानमा लागू हुने एउटा आधिकारिक राष्ट्रिय सूचकाङ्क हाल छैन।",
}

STALENESS_EN = {
    "en": "Every value carries its observation time, retrieval time and an age in hours. If the newest reading is older than "
    "8 hours the row is marked stale and no new value is invented to replace it.",
    "ne": "हरेक मानसँग नापिएको समय, ल्याइएको समय र घण्टामा उमेर दिइन्छ। यदि नयाँ रिडिङ ८ घण्टा भन्दा पुरानो छ भने त्यसलाई "
    "पुरानो (stale) चिन्ह लगाइन्छ र नयाँ मान बनाइँदैन।",
}

DISCLAIMER_EN = {
    "en": "AIRWISE describes reported readings only. It does not predict individual health effects and does not claim to "
    "identify what caused a reading.",
    "ne": "AIRWISE ले सूचित गरिएका रिडिङहरू मात्र वर्णन गर्छ। यसले व्यक्तिगत स्वास्थ्य असर भविष्यवाणी गर्दैन र रिडिङको "
    "कारण पहिचान गरेको दावी गर्दैन।",
}


def explanation(pollutant: Optional[str], lang: str = "en") -> dict:
    lang = "ne" if lang == "ne" else "en"
    guidance = ""
    label = ""
    if pollutant:
        label = (POLLUTANT_LABEL_NE if lang == "ne" else POLLUTANT_LABEL).get(pollutant, pollutant)
    return {
        "lang": lang,
        "units": UNITS_EN[lang],
        "aqi_vs_concentration": AQI_VS_CONCENTRATION_EN[lang],
        "gaps": GAPS_EN[lang],
        "scale": SCALE_EN[lang],
        "scale_reference": SCALE_REFERENCE,
        "guidance": guidance,
        "staleness": STALENESS_EN[lang],
        "disclaimer": DISCLAIMER_EN[lang],
        "pollutant_label": label,
    }


def guidance_for(index: Optional[int], lang: str = "en") -> str:
    if index is None:
        return "" if lang == "ne" else "No category is reported, so no category guidance applies."
    table = CATEGORY_GUIDANCE_NE if lang == "ne" else CATEGORY_GUIDANCE_EN
    return table.get(category_from_aqi(index), "")


def gap_summary(gaps: list[dict], lang: str = "en") -> str:
    if not gaps:
        return "" if lang == "ne" else "The requested period has no missing hourly values."
    hours = sum(gap["hours"] for gap in gaps)
    first = gaps[0]
    if lang == "ne":
        return (
            f"{len(gaps)} अवधिमा जम्मा {hours} घण्टाको मान छैन। पहिलो: {first['start_local']} देखि {first['end_local']} सम्म।"
        )
    return (
        f"{hours} hourly values are missing across {len(gaps)} interval(s). "
        f"Longest/first: {first['start_local']} to {first['end_local']}."
    )


def staleness_statement(provenance: Optional[dict], lang: str = "en") -> str:
    if not provenance:
        return "" if lang == "ne" else "No provenance is available because no reading was found."
    observed = provenance.get("observed_at_utc")
    if not observed:
        return "" if lang == "ne" else "Observation time is unknown."
    local = local_label(observed + timedelta())
    kind = provenance.get("data_kind")
    if lang == "ne":
        base = f"अन्तिम मान {local} मा नापिएको।"
        if kind == "modeled":
            base = f"अन्तिम मान {local} (मोडेल अनुमान)।"
        if provenance.get("stale"):
            base += " यो पुरानो (stale) चिन्ह लगाइएको छ।"
        return base
    base = f"Last value observed at {local}."
    if kind == "modeled":
        base = f"Last model value valid at {local}."
    if provenance.get("stale"):
        base += " Marked stale."
    return base
