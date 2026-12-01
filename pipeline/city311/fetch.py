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

from . import arcgis, store
from .config import CityConfig

# Re-read this much before our newest status change, in case edits landed late.
OVERLAP_MS = 3 * 24 * 3600 * 1000


def clean(value: Any) -> str | None:
    """Trim, collapse whitespace (the city's text has non-breaking spaces and padding)."""
    if value is None:
        return None
    text = " ".join(str(value).replace("\xa0", " ").split())
    return text or None


def to_ms(value: Any) -> int | None:
    return int(value) if isinstance(value, (int, float)) else None


def normalize(cfg: CityConfig, attrs: dict[str, Any]) -> tuple[dict | None, str | None]:
    """Turn one source row into a database row, or say why it can't be used."""
    f = cfg.fields
    rid = clean(attrs.get(f["id"]))
    if not rid:
        return None, "no request number"
    created = to_ms(attrs.get(f["created"]))
    if created is None:
        return None, "no created date"
    closed = to_ms(attrs.get(f["closed"]))
    if closed is not None and closed < created:
        return None, "closed before it was created"
    area = clean(attrs.get(f["area"]))
    if area:
        area = cfg.area_aliases.get(area, area)
    return {
        "city": cfg.id,
        "id": rid,
        "type": clean(attrs.get(f["type"])),
        "created_ms": created,
        "due_ms": to_ms(attrs.get(f["due"])) if "due" in f else None,
        "closed_ms": closed,
        "status": clean(attrs.get(f["status"])),
        "status_ms": to_ms(attrs.get(f["status_date"])),
        "outcome": clean(attrs.get(f["outcome"])) if "outcome" in f else None,
        "area": area,
        "agency": clean(attrs.get(f["agency"])) if "agency" in f else None,
    }, None


def arcgis_timestamp(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def fetch_city(
    cfg: CityConfig,
    con: sqlite3.Connection,
    *,
    client: httpx.Client | None = None,
    full: bool = False,
    log=print,
) -> dict:
    """Fetch and store. Returns a summary including why any rows were rejected."""
    own_client = client is None
    client = client or arcgis.make_client()
    f = cfg.fields
    rejected: Counter[str] = Counter()
    read = 0
    modes = set()
    try:
        for layer in cfg.layers:
            # A layer is read in full the first time, then only for recent changes.
            # Tracked per layer so an interrupted first run picks up where it stopped.
            done = con.execute("SELECT 1 FROM layers_done WHERE city = ? AND layer = ?", (cfg.id, layer)).fetchone()
            newest = store.newest_status_ms(con, cfg.id) if (done and not full) else None
            where = cfg.where
            if newest is not None:
                since = arcgis_timestamp(newest - OVERLAP_MS)
                where = f"({cfg.where}) AND ({f['status_date']} >= TIMESTAMP '{since}' OR {f['created']} >= TIMESTAMP '{since}')"
            modes.add("incremental" if newest is not None else "full")
            batch: list[dict] = []
            for attrs in arcgis.iter_rows(
                client,
                layer,
                oid_field=arcgis.oid_field(client, layer),
                out_fields=list(f.values()),
                where=where,
                page_size=cfg.page_size,
            ):
                read += 1
                row, why = normalize(cfg, attrs)
                if row is None:
                    rejected[why] += 1
                    continue
                batch.append(row)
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

    con.execute(
        "INSERT INTO runs (city, ran_at, mode, rows_read, rows_rejected) VALUES (?, ?, ?, ?, ?)",
        (cfg.id, datetime.now(timezone.utc).isoformat(timespec="seconds"), mode, read, sum(rejected.values())),
    )
    con.commit()
    return {"mode": mode, "rows_read": read, "rejected": dict(rejected)}
