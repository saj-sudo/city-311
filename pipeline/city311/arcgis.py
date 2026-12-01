"""Read an ArcGIS REST layer page by page.

Both launch cities publish 311 through ArcGIS REST. A layer returns at most
`page_size` rows per call, so we walk it in object-id order: ask for rows with
an id above the last one seen until a page comes back short.

Only the fields the city file names are requested. Street addresses and
resident-entered details are never downloaded.
"""
from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any

import httpx

USER_AGENT = "city311 (public-interest 311 analysis; github.com/saj-sudo/city-311)"


class SourceError(RuntimeError):
    """The city's server did not give us usable data."""


def _get(client: httpx.Client, url: str, params: dict[str, Any], tries: int = 4) -> dict:
    """GET with a few patient retries. ArcGIS reports errors inside a 200 body."""
    last = ""
    for attempt in range(tries):
        try:
            r = client.get(url, params=params)
            if r.status_code == 200:
                body = r.json()
                if "error" not in body:
                    return body
                last = f"server error: {body['error']}"
            else:
                last = f"HTTP {r.status_code}"
        except (httpx.HTTPError, ValueError) as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 * (attempt + 1))
    raise SourceError(f"Could not read {url} after {tries} tries ({last}).")


def iter_rows(
    client: httpx.Client,
    layer_url: str,
    *,
    oid_field: str,
    out_fields: list[str],
    where: str = "1=1",
    page_size: int = 1000,
) -> Iterator[dict[str, Any]]:
    """Yield every row's attributes matching `where`, in object-id order."""
    fields = sorted(set(out_fields) | {oid_field})
    last_oid = -1
    while True:
        body = _get(
            client,
            f"{layer_url}/query",
            {
                "where": f"({where}) AND {oid_field} > {last_oid}",
                "outFields": ",".join(fields),
                "orderByFields": f"{oid_field} ASC",
                "resultRecordCount": page_size,
                "returnGeometry": "false",
                "f": "json",
            },
        )
        feats = body.get("features", [])
        for f in feats:
            yield f["attributes"]
        if not feats:
            return
        last_oid = max(f["attributes"][oid_field] for f in feats)
        # A short page with no "more rows" flag means we have reached the end.
        if len(feats) < page_size and not body.get("exceededTransferLimit"):
            return


def oid_field(client: httpx.Client, layer_url: str) -> str:
    """Ask the layer what its object-id column is called. It differs between a city's own layers."""
    meta = _get(client, layer_url, {"f": "json"})
    if meta.get("objectIdField"):
        return meta["objectIdField"]
    for f in meta.get("fields", []):
        if f.get("type") == "esriFieldTypeOID":
            return f["name"]
    raise SourceError(f"{layer_url} does not name an object-id field, so it cannot be read page by page.")


def count_rows(client: httpx.Client, layer_url: str, where: str = "1=1") -> int:
    body = _get(client, f"{layer_url}/query", {"where": where, "returnCountOnly": "true", "f": "json"})
    return int(body["count"])


def make_client() -> httpx.Client:
    return httpx.Client(timeout=90, headers={"User-Agent": USER_AGENT}, follow_redirects=True)
