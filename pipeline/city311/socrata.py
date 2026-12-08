"""Read a Socrata dataset page by page.

Asks only for the columns the city file names ($select), in the dataset's own
row order ($order=:id) so paging is stable while the city keeps adding rows.
Street addresses, coordinates and resident-entered text are never requested.
An app token is optional: set SOCRATA_APP_TOKEN to be throttled less.
"""
from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Any

import httpx

from . import net
from .arcgis import USER_AGENT, SourceError


def _get(client: httpx.Client, url: str, params: dict[str, Any], tries: int = net.TRIES) -> list[dict]:
    def check(r: httpx.Response) -> list[dict]:
        net.give_up_on(r, url)
        if r.status_code != 200:
            raise net.Retry(f"HTTP {r.status_code}: {r.text[:200]}")
        body = r.json()
        if not isinstance(body, list):
            raise net.Retry(f"unexpected answer: {str(body)[:200]}")
        return body
    return net.call(client, url, params, check, tries=tries)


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
