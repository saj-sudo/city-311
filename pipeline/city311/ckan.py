"""Read a CKAN DataStore table page by page.

A layer is written "<portal address>#<resource id>". Rows are read through the portal's SQL
endpoint in `_id` order, asking only for the columns the city file names. Street addresses,
coordinates and free text are never selected.
"""
from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any

import httpx

from .arcgis import USER_AGENT, SourceError


def split(layer: str) -> tuple[str, str]:
    base, _, resource = layer.partition("#")
    if not resource:
        raise SourceError(f"A CKAN layer is written '<portal address>#<resource id>'; got {layer!r}.")
    return base.rstrip("/"), resource


def _sql(client: httpx.Client, base: str, sql: str, tries: int = 4) -> list[dict]:
    last = ""
    for attempt in range(tries):
        try:
            r = client.get(f"{base}/api/3/action/datastore_search_sql", params={"sql": sql})
            body = r.json()
            if r.status_code == 200 and body.get("success"):
                return body["result"]["records"]
            last = f"HTTP {r.status_code}: {str(body.get('error'))[:200]}"
            if r.status_code in (400, 409):
                break  # a query the portal rejects will be rejected again
        except (httpx.HTTPError, ValueError) as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 * (attempt + 1))
    raise SourceError(f"Could not read {base} ({last}).")


def iter_rows(client: httpx.Client, layer: str, *, out_fields: list[str], where: str = "", page_size: int = 20000) -> Iterator[dict[str, Any]]:
    """Yield every row matching `where`, holding only the named columns."""
    base, resource = split(layer)
    columns = ", ".join(f'"{c}"' for c in sorted(set(out_fields)))
    last_id = 0
    while True:
        clause = f'"_id" > {last_id}' + (f" AND ({where})" if where else "")
        page = _sql(client, base, f'SELECT "_id", {columns} FROM "{resource}" WHERE {clause} ORDER BY "_id" LIMIT {page_size}')
        for row in page:
            last_id = row.pop("_id")
            yield row
        if len(page) < page_size:
            return


def count_rows(client: httpx.Client, layer: str, where: str = "") -> int:
    base, resource = split(layer)
    return int(_sql(client, base, f'SELECT count(*) AS n FROM "{resource}"' + (f" WHERE {where}" if where else ""))[0]["n"])


def make_client() -> httpx.Client:
    return httpx.Client(timeout=180, headers={"User-Agent": USER_AGENT}, follow_redirects=True)
