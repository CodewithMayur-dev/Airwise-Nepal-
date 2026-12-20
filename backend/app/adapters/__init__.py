"""Source adapters.

Only these modules know anything about a provider's JSON shape. Everything they
return is already normalised (see :mod:`app.normalization`) and carries
provenance, so the analysis and interface layers never re-derive it.
"""

from __future__ import annotations

__all__ = ["openaq", "open_meteo", "demo"]
