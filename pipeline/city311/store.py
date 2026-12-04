"""The working database.

One row per service request, holding only what the analysis needs. There is no
address column and no free-text column: the published site works from
neighborhood-level aggregates, so the pipeline never keeps anything finer.
The file is gitignored; only aggregates leave this machine.
"""
from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    city        TEXT NOT NULL,
    id          TEXT NOT NULL,
    type        TEXT,
    created_ms  INTEGER,
    due_ms      INTEGER,
    closed_ms   INTEGER,
    status      TEXT,
    status_ms   INTEGER,
    outcome     TEXT,
    area        TEXT,
    agency      TEXT,
    PRIMARY KEY (city, id)
);
CREATE INDEX IF NOT EXISTS requests_created ON requests (city, created_ms);
CREATE TABLE IF NOT EXISTS layers_done (
    city TEXT NOT NULL, layer TEXT NOT NULL, PRIMARY KEY (city, layer)
);
CREATE TABLE IF NOT EXISTS runs (
    city TEXT NOT NULL, ran_at TEXT NOT NULL, mode TEXT NOT NULL,
    rows_read INTEGER NOT NULL, rows_rejected INTEGER NOT NULL
);
"""

COLUMNS = ("city", "id", "type", "created_ms", "due_ms", "closed_ms", "status", "status_ms", "outcome", "area", "agency")


def connect(path: Path | str) -> sqlite3.Connection:
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def upsert(con: sqlite3.Connection, rows: Iterable[dict]) -> int:
    """Insert or replace by (city, id). Re-running a fetch never duplicates a request."""
    sql = f"INSERT OR REPLACE INTO requests ({', '.join(COLUMNS)}) VALUES ({', '.join('?' * len(COLUMNS))})"
    batch = [tuple(r.get(c) for c in COLUMNS) for r in rows]
    con.executemany(sql, batch)
    return len(batch)


def newest_status_ms(con: sqlite3.Connection, city: str) -> int | None:
    row = con.execute("SELECT MAX(status_ms) FROM requests WHERE city = ?", (city,)).fetchone()
    return row[0]


def prune_unseen(con: sqlite3.Connection, city: str, since_ms: int, seen_ids: set, *, min_ratio: float = 0.5) -> int:
    """Delete stored requests created since `since_ms` that the city no longer returns.

    The incremental read only sees rows whose status changed, so a request the city
    later removed or re-typed stays in our copy and the counts drift above the city's
    (DC +9, New York +125 on 2026-12-03). A full re-read of the recent window names
    what the city still has; the rest go.

    Refuses to delete anything (returns 0) when the re-read returned fewer than
    `min_ratio` of what we hold for the window, so a half-answered portal can never
    empty the table.
    """
    held = {r[0] for r in con.execute("SELECT id FROM requests WHERE city = ? AND created_ms >= ?", (city, since_ms))}
    if not held:
        return 0
    stale = held - seen_ids
    if len(held - stale) < len(held) * min_ratio:
        return 0
    con.executemany("DELETE FROM requests WHERE city = ? AND id = ?", [(city, i) for i in stale])
    return len(stale)
