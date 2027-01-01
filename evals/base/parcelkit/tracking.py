"""The history of a parcel: a list of (time, place, status), oldest first."""

import sqlite3
from datetime import datetime

FINAL = {"delivered", "returned"}


def latest(events: list[tuple]) -> tuple | None:
    """The newest event, or None if nothing has happened yet."""
    return max(events, key=lambda e: e[0]) if events else None


def is_done(events: list[tuple]) -> bool:
    last = latest(events)
    return last is not None and last[2] in FINAL


def hours_since(events: list[tuple], now: datetime) -> float | None:
    """Hours since the last event, or None if there is no event."""
    last = latest(events)
    return None if last is None else (now - last[0]).total_seconds() / 3600


def find(db: sqlite3.Connection, code: str) -> list[tuple]:
    """All events of one parcel from the database, oldest first."""
    return db.execute(
        "SELECT time, place, status FROM events WHERE code = ? ORDER BY time", (code,)
    ).fetchall()
