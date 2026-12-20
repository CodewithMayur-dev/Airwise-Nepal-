"""Experimental rolling review prompts using only preceding observations."""

import math
import statistics
from typing import Sequence

MIN_HISTORY = 12


def _valid(value):
    return value is not None and math.isfinite(value) and value >= 0


def rolling_baseline(values: Sequence[float | None], window: int = 48) -> list[float | None]:
    if window < 1:
        raise ValueError("window must be positive")
    result = []
    for index in range(len(values)):
        history = [v for v in values[max(0, index - window):index] if _valid(v)]
        result.append(statistics.median(history) if len(history) >= MIN_HISTORY else None)
    return result


def score(values: Sequence[float | None], window: int = 48) -> list[dict]:
    baselines = rolling_baseline(values, window)
    results = []
    for index, (value, base) in enumerate(zip(values, baselines)):
        status, rating = "not_enough_history", None
        if not _valid(value):
            status = "missing"
        elif base is not None:
            history = [v for v in values[max(0, index - window):index] if _valid(v)]
            mad = statistics.median(abs(v - base) for v in history)
            if mad == 0:
                status = "flat_history"
            else:
                rating = round((value - base) / (1.4826 * mad), 2)
                status = "review_prompt" if abs(rating) >= 3 else "normal"
        results.append({"value": value if _valid(value) else None, "baseline": base,
                        "score": rating, "status": status})
    return results


def summary(scores: Sequence[dict]) -> dict:
    return {"scored_hours": sum(s["score"] is not None for s in scores),
            "review_prompts": sum(s["status"] == "review_prompt" for s in scores),
            "note": "Experimental review prompts cannot establish a cause."}


def enabled(flag: bool | None = None) -> dict:
    from ..config import get_settings
    active = get_settings().enable_anomaly if flag is None else flag
    return {"enabled": active, "reason": None if active else "anomaly_scoring_disabled",
            "note": summary([])["note"]}
