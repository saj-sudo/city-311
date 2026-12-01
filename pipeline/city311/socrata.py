"""Read a Socrata dataset page by page.

Asks only for the columns the city file names ($select), in the dataset's own
row order ($order=:id) so paging is stable while the city keeps adding rows.
Street addresses, coordinates and resident-entered text are never requested.
An app token is optional: set SOCRATA_APP_TOKEN to be throttled less.
"""
from __future__ import annotations

import os
import time
from collections.abc import Iterator
from typing import Any

import httpx

from .arcgis import USER_AGENT, SourceError


def _get(client: httpx.Client, url: str, params: dict[str, Any], tries: int = 4) -> list[dict]:
    last = ""
    for attempt in range(tries):
        try:
            r = client.get(url, params=params)
            if r.status_code == 200:
                body = r.json()
                if isinstance(body, list):
                    return body
                last = f"unexpected answer: {str(body)[:200]}"
            else:
                last = f"HTTP {r.status_code}: {r.text[:200]}"
                if r.status_code == 400:
                    break  # a query the portal rejects will be rejected again
        except (httpx.HTTPError, ValueError) as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 * (attempt + 1))
    raise SourceError(f"Could not read {url} ({last}).")


def iter_rows(
    client: httpx.Client,
    resource_url: str,
    *,
    out_fields: list[str],
    where: str = "",
    page_size: int = 50000,
) -> Iterator[dict[str, Any]]:
    """Yield every row matching `where`, holding only the named columns."""
    offset = 0
    while True:
        params = {"$select": ",".join(sorted(set(out_fields))), "$order": ":id", "$limit": page_size, "$offset": offset}
        if where:
            params["$where"] = where
        page = _get(client, resource_url, params)
        yield from page
        if len(page) < page_size:
            return
        offset += page_size


def count_rows(client: httpx.Client, resource_url: str, where: str = "") -> int:
    params = {"$select": "count(*) as n"}
    if where:
        params["$where"] = where
    return int(_get(client, resource_url, params)[0]["n"])


def make_client() -> httpx.Client:
    headers = {"User-Agent": USER_AGENT}
    if os.environ.get("SOCRATA_APP_TOKEN"):
        headers["X-App-Token"] = os.environ["SOCRATA_APP_TOKEN"]
    return httpx.Client(timeout=120, headers=headers, follow_redirects=True)
