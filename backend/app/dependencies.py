"""FastAPI dependencies live in ``app.db`` (re-exported for convenience)."""

from __future__ import annotations

from .db import SessionLocal, Base, engine, get_db, init_db  # noqa: F401
