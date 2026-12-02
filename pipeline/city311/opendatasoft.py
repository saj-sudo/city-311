"""Read an OpenDataSoft dataset.

A layer is the dataset's API address, ".../api/explore/v2.1/catalog/datasets/<id>". Rows come
from the export endpoint, which has no paging limit (the records endpoint stops at 10,000), and
only the columns the city file names are selected. Addresses, coordinates and free text are
never asked for.
"""
from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any

import httpx

from .arcgis import USER_AGENT, SourceError


def _get(client: httpx.Client, url: str, params: dict[str, Any], tries: int = 4) -> Any:
    last = ""
    for attempt in range(tries):
        try:
            r = client.get(url, params=params)
            if r.status_code == 200:
                return r.json()
            last = f"HTTP {r.status_code}: {r.text[:200]}"
            if r.status_code == 400:
                break  # a query the portal rejects will be rejected again
        except (httpx.HTTPError, ValueError) as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 * (attempt + 1))
    raise SourceError(f"Could not read {url} ({last}).")


def iter_rows(client: httpx.Client, layer: str, *, out_fields: list[str], where: str = "") -> Iterator[dict[str, Any]]:
    """Yield every row matching `where`, holding only the named columns."""
    params = {"select": ",".join(sorted(set(out_fields))), "order_by": ",".join(sorted(set(out_fields))[:1])}
    if where:
        params["where"] = where
    rows = _get(client, f"{layer.rstrip('/')}/exports/json", params)
    if not isinstance(rows, list):
        raise SourceError(f"Unexpected answer from {layer}: {str(rows)[:200]}")
    yield from rows


def count_rows(client: httpx.Client, layer: str, where: str = "") -> int:
    params = {"select": "count(*) as n", "limit": 1}
    if where:
        params["where"] = where
    body = _get(client, f"{layer.rstrip('/')}/records", params)
    return int(body["results"][0]["n"])


def make_client() -> httpx.Client:
    return httpx.Client(timeout=300, headers={"User-Agent": USER_AGENT}, follow_redirects=True)
