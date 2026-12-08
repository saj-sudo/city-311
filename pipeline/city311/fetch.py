"""Fetch a city's requests into the working database.

A full fetch reads every row in every configured layer. An incremental fetch
reads only rows whose status changed since shortly before the newest one we
hold, and upserts them, so a request that closes today replaces its open self.
"""
from __future__ import annotations

import sqlite3
from collections import Counter
from datetime import datetime, timezone
from typing import Any

import httpx

from zoneinfo import ZoneInfo

from . import readers, store
from .config import CityConfig
from .times import DAY_MS, start_of_day, to_ms as _to_ms

# The status written for a request the city's own duplicate column flags. City files map it to "duplicate".
DUPLICATE_STATUS = "(flagged duplicate)"

# Re-read this much before our newest status change, in case edits landed late.
OVERLAP_MS = 3 * 24 * 3600 * 1000
# The recent window a reconcile re-reads in full (verify.py checks the last 30 days).
RECONCILE_DAYS = 35


def clean(value: Any) -> str | None:
    """Trim, collapse whitespace (the city's text has non-breaking spaces and padding)."""
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)  # some cities store a district or request number as 19.0
    text = " ".join(str(value).replace("\xa0", " ").split())
    return text or None


def normalize(cfg: CityConfig, attrs: dict[str, Any]) -> tuple[dict | None, str | None]:
    """Turn one source row into a database row, or say why it can't be used."""
    f = cfg.fields
    tz = ZoneInfo(cfg.timezone)

    def when(name: str, whole_days: bool = cfg.day_precision) -> int | None:
        ms = _to_ms(attrs.get(f[name]), tz) if name in f else None
        # Where the city gives some dates with no time of day, compare whole days throughout.
        return start_of_day(ms, tz) if (ms is not None and whole_days) else ms

    rid = clean(attrs.get(f["id"]))
    if not rid:
        return None, "no request number"
    created = when("created")
    if created is None:
        return None, "no created date"
    closed = when("closed")
    status = clean(attrs.get(f["status"]))
    if "duplicate" in f and str(attrs.get(f["duplicate"])).strip().lower() in ("true", "1", "yes", "y"):
        # The city flags duplicates in a column of their own, whatever the status says.
        status = DUPLICATE_STATUS
    if closed is None and cfg.closed_fallback and cfg.status.get(status or "") == "closed":
        closed = when("status_date")
    if closed is not None and closed < created:
        return None, "closed before it was created"
    area = clean(attrs.get(f["area"]))
    if area:
        if area in cfg.area_aliases:
            area = cfg.area_aliases[area] or None  # an alias of "" means "this is not a place"
        elif cfg.area_strict:
            area = None
        elif cfg.area_title_case:
            area = area.title()
        elif cfg.area_format:
            area = cfg.area_format.format(area)
    return {
        "city": cfg.id,
        "id": rid,
        "type": clean(attrs.get(f["type"])),
        "created_ms": created,
        "due_ms": when("due"),
        "closed_ms": closed,
        "status": status,
        "status_ms": when("status_date", False),
        "outcome": clean(attrs.get(f["outcome"])) if "outcome" in f else None,
        "area": area,
        "agency": clean(attrs.get(f["agency"])) if "agency" in f else None,
    }, None


def fetch_city(
    cfg: CityConfig,
    con: sqlite3.Connection,
    *,
    client: httpx.Client | None = None,
    full: bool = False,
    reconcile: bool = False,
    log=print,
) -> dict:
    """Fetch and store. Returns a summary including why any rows were rejected."""
    own_client = client is None
    client = client or readers.make_client(cfg)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    created_since = now_ms - cfg.since_days * DAY_MS if cfg.since_days else None
    # A reconcile re-reads the last RECONCILE_DAYS in full and drops stored rows the city
    # no longer returns; without it, requests the city later removes or re-types linger.
    reconcile_since = now_ms - RECONCILE_DAYS * DAY_MS if reconcile else None
    seen_ids: set = set()
    rejected: Counter[str] = Counter()
    read = 0
    modes = set()
    try:
        for layer in cfg.layers:
            # A layer is read in full the first time, then only for recent changes.
            # Tracked per layer so an interrupted first run picks up where it stopped.
            done = con.execute("SELECT 1 FROM layers_done WHERE city = ? AND layer = ?", (cfg.id, layer)).fetchone()
            newest = store.newest_status_ms(con, cfg.id) if (done and not full and "status_date" in cfg.fields) else None
            changed_since = newest - OVERLAP_MS if newest is not None else None
            layer_created_since = created_since
            if reconcile_since is not None and newest is not None:
                changed_since = None
                layer_created_since = max(created_since or 0, reconcile_since)
                modes.add("reconcile")
            elif reconcile_since is not None and changed_since is None and (created_since is None or created_since <= reconcile_since):
                # This layer is being read in full anyway (no status date to follow), which covers the window.
                modes.add("reconcile")
                modes.add("full")
            else:
                modes.add("incremental" if newest is not None else "full")
            if not done and not full and cfg.chunk_days and layer_created_since is not None:
                # A first read taken a slice at a time, cut short last time (NYC's takes 20 minutes or
                # more against a server that sheds load). Slices run oldest first, so everything
                # before the newest stored request's slice is already here: start one slice back.
                held = con.execute("SELECT max(created_ms) FROM requests WHERE city = ?", (cfg.id,)).fetchone()[0]
                if held is not None and held - cfg.chunk_days * DAY_MS > layer_created_since:
                    layer_created_since = held - cfg.chunk_days * DAY_MS
                    modes.add("resumed")
                    log(f"  {cfg.id}: resuming the first read from {datetime.fromtimestamp(layer_created_since / 1000, timezone.utc):%Y-%m-%d}")
            batch: list[dict] = []
            for attrs in readers.iter_rows(client, cfg, layer, changed_since_ms=changed_since, created_since_ms=layer_created_since):
                read += 1
                row, why = normalize(cfg, attrs)
                if row is None:
                    rejected[why] += 1
                    continue
                batch.append(row)
                seen_ids.add(row["id"])
                if len(batch) >= 20000:
                    store.upsert(con, batch)
                    con.commit()
                    batch.clear()
                    log(f"  {cfg.id}: {read:,} rows read")
            store.upsert(con, batch)
            con.execute("INSERT OR IGNORE INTO layers_done (city, layer) VALUES (?, ?)", (cfg.id, layer))
            con.commit()
    finally:
        if own_client:
            client.close()
    mode = "+".join(sorted(modes))
    if reconcile_since is not None and "reconcile" in modes:
        dropped = store.prune_unseen(con, cfg.id, reconcile_since, seen_ids)
        if dropped:
            log(f"  {cfg.id}: dropped {dropped:,} stored requests the city no longer returns")
    if cfg.since_days:
        # The window moved on; rows that fell out of it are no longer needed.
        con.execute("DELETE FROM requests WHERE city = ? AND created_ms < ?", (cfg.id, created_since - 30 * DAY_MS))

    con.execute(
        "INSERT INTO runs (city, ran_at, mode, rows_read, rows_rejected) VALUES (?, ?, ?, ?, ?)",
        (cfg.id, datetime.now(timezone.utc).isoformat(timespec="seconds"), mode, read, sum(rejected.values())),
    )
    con.commit()
    return {"mode": mode, "rows_read": read, "rejected": dict(rejected)}
