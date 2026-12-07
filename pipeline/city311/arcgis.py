"""Read an ArcGIS REST layer page by page.

Both launch cities publish 311 through ArcGIS REST. A layer returns at most
`page_size` rows per call, so we walk it in object-id order: ask for rows with
an id above the last one seen until a page comes back short.

Only the fields the city file names are requested. Street addresses and
resident-entered details are never downloaded.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import httpx

from . import net
from .net import SourceError

USER_AGENT = "city311 (public-interest 311 analysis; github.com/saj-sudo/city-311)"


def _get(client: httpx.Client, url: str, params: dict[str, Any], tries: int = net.TRIES) -> dict:
    """GET with patient retries. ArcGIS reports errors, throttling included, inside a 200 body."""
    def check(r: httpx.Response) -> dict:
        net.give_up_on(r, url)
        if r.status_code != 200:
            raise net.Retry(f"HTTP {r.status_code}")
        body = r.json()
        if "error" not in body:
            return body
        code = (body["error"] or {}).get("code") if isinstance(body["error"], dict) else None
        if code in (400, 401, 403, 498, 499):
            raise SourceError(f"Could not read {url} (server error: {body['error']}).")
        raise net.Retry(f"server error: {body['error']}")
    return net.call(client, url, params, check, tries=tries)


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
