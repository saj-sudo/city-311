"""One way to read any city, whatever software its open-data portal runs.

fetch.py and scripts/verify.py ask for rows and counts in terms of time
("changed since", "filed since"); this module turns that into each portal's
own query language, so nothing else has to know which portal a city uses.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import httpx

from . import arcgis, ckan, opendatasoft, socrata
from .config import CityConfig
import time

from .times import DAY_MS, local_text, utc_text
from zoneinfo import ZoneInfo


def make_client(cfg: CityConfig) -> httpx.Client:
    return {"socrata": socrata.make_client, "ckan": ckan.make_client, "opendatasoft": opendatasoft.make_client}.get(cfg.source_kind, arcgis.make_client)()


def _col(cfg: CityConfig, name: str) -> str:
    """A [fields] value as it must be written in a filter: itself, or the expression it stands for."""
    return f"({cfg.computed[name]})" if name in cfg.computed else name


def _all(parts: list[str]) -> str:
    return " AND ".join(f"({p})" for p in parts if p and p != "1=1")


def _since(cfg: CityConfig, column: str, ms: int) -> str:
    column = _col(cfg, column)
    if cfg.source_kind == "ckan":
        return f"\"{column}\" >= '{local_text(ms, ZoneInfo(cfg.timezone), cfg.date_sep)}'"
    if cfg.source_kind == "socrata":
        return f"{column} >= '{local_text(ms, ZoneInfo(cfg.timezone), cfg.date_sep)}'"
    if cfg.source_kind == "opendatasoft":
        return f"{column} >= date'{utc_text(ms).replace(' ', 'T')}Z'"
    return f"{column} >= TIMESTAMP '{utc_text(ms)}'"


def _until(cfg: CityConfig, column: str, ms: int) -> str:
    return _since(cfg, column, ms).replace(" >= ", " <= ", 1)


def iter_rows(
    client: httpx.Client,
    cfg: CityConfig,
    layer: str,
    *,
    changed_since_ms: int | None = None,
    created_since_ms: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Rows from one layer. `changed_since_ms` also keeps anything filed since then."""
    f = cfg.fields
    parts = [cfg.where]
    if created_since_ms is not None:
        parts.append(_since(cfg, f["created"], created_since_ms))
    if changed_since_ms is not None and "status_date" in f:
        parts.append(f"{_since(cfg, f['status_date'], changed_since_ms)} OR {_since(cfg, f['created'], changed_since_ms)}")
    fields = sorted(set(f.values()))
    if cfg.source_kind == "socrata":
        fields = [f"{cfg.computed[c]} as {c}" if c in cfg.computed else c for c in fields]
        if cfg.chunk_days and created_since_ms is not None and changed_since_ms is None:
            # A first full read of a very large dataset, taken a slice of days at a time.
            step = cfg.chunk_days * DAY_MS
            start, end = created_since_ms, int(time.time() * 1000) + DAY_MS
            while start < end:
                stop = min(start + step, end)
                window = _all([cfg.where, _since(cfg, f["created"], start), _since(cfg, f["created"], stop).replace(" >= ", " < ", 1)])
                yield from socrata.iter_rows(client, layer, out_fields=fields, where=window, page_size=cfg.page_size)
                start = stop
            return
        yield from socrata.iter_rows(client, layer, out_fields=fields, where=_all(parts), page_size=cfg.page_size)
    elif cfg.source_kind == "opendatasoft":
        yield from opendatasoft.iter_rows(client, layer, out_fields=fields, where=_all(parts))
    elif cfg.source_kind == "ckan":
        yield from ckan.iter_rows(client, layer, out_fields=fields, where=_all(parts), page_size=cfg.page_size)
    else:
        yield from arcgis.iter_rows(
            client, layer, oid_field=arcgis.oid_field(client, layer), out_fields=fields,
            where=_all(parts) or "1=1", page_size=cfg.page_size,
        )


def count_rows(client: httpx.Client, cfg: CityConfig, layer: str, *, type_value: str, created_from_ms: int, created_to_ms: int) -> int:
    """How many requests of one type the city itself says were filed in a span."""
    f = cfg.fields
    quoted = type_value.replace("'", "''")
    type_col = f"\"{f['type']}\"" if cfg.source_kind == "ckan" else _col(cfg, f["type"])
    where = _all([cfg.where, f"{type_col} = '{quoted}'", _since(cfg, f["created"], created_from_ms), _until(cfg, f["created"], created_to_ms)])
    if cfg.source_kind == "socrata":
        return socrata.count_rows(client, layer, where)
    if cfg.source_kind == "ckan":
        return ckan.count_rows(client, layer, where)
    if cfg.source_kind == "opendatasoft":
        return opendatasoft.count_rows(client, layer, where)
    return arcgis.count_rows(client, layer, where)
