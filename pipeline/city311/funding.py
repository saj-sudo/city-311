"""Open public grants that could pay for the work behind a service, from Funding Atlas.

Funding Atlas (https://saj-sudo.github.io/funding-atlas/) publishes each state's funding
programs as one JSON file. For a city we keep only programs that are open or forecast and
that a city or county government may apply for, grouped by the atlas's own category. The
site shows them on a service page as money the CITY could seek, never as help for a resident.

Records are ODbL-1.0, attributed in NOTICE.md. A state with no file (the atlas does not read
every state) simply has no funding section. A failed download keeps the last published file.
"""
from __future__ import annotations

from datetime import datetime, timezone

import httpx

from .arcgis import USER_AGENT
from .config import CityConfig

BASE = "https://saj-sudo.github.io/funding-atlas"
LOCAL_GOVERNMENT = {"government_municipal", "government_county"}
LIVE = {"open", "forecasted"}


def _custom(item: dict, key: str):
    return ((item.get("customFields") or {}).get(key) or {}).get("value")


def select(items: list[dict], wanted: set[str]) -> dict[str, list[dict]]:
    """Programs by category: live, open to local government, in a category some service uses."""
    out: dict[str, list[dict]] = {}
    for item in items:
        if (item.get("status") or {}).get("value") not in LIVE:
            continue
        if not {a.get("value") for a in item.get("acceptedApplicantTypes") or []} & LOCAL_GOVERNMENT:
            continue
        cats = _custom(item, "categories") or []
        cats = cats if isinstance(cats, list) else [c.strip() for c in str(cats).split(",")]
        close = ((item.get("keyDates") or {}).get("closeDate") or {}).get("date")
        row = {
            "title": item.get("title"),
            "agency": ((item.get("funders") or {}).get("primary") or {}).get("name"),
            "status": item["status"]["value"],
            "closes": close,
            "kind": _custom(item, "fundingType"),
            "url": item.get("source"),
            "atlas_url": _custom(item, "atlasPage"),
        }
        for cat in cats:
            if cat in wanted and row["title"] and row["url"]:
                out.setdefault(cat, []).append(row)
    for rows in out.values():
        rows.sort(key=lambda r: (r["status"] != "open", r["closes"] or "9999", r["title"]))
    return out


def fetch_funding(cfg: CityConfig, client: httpx.Client | None = None) -> dict | None:
    """The funding file for a city's state, or None when there is nothing to show or the read failed."""
    wanted = {s.funding for s in cfg.services if s.funding}
    if not cfg.state or not wanted:
        return None
    own = client is None
    client = client or httpx.Client(timeout=60, headers={"User-Agent": USER_AGENT}, follow_redirects=True)
    try:
        r = client.get(f"{BASE}/commongrants/{cfg.state.lower()}.json")
        if r.status_code != 200:
            return None
        body = r.json()
    except (httpx.HTTPError, ValueError):
        return None
    finally:
        if own:
            client.close()
    by_category = select(body.get("items", []), wanted)
    if not by_category:
        return None
    return {
        "state": cfg.state,
        "atlas_generated": body.get("generatedAt"),
        "read_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": {"name": "Funding Atlas", "url": f"{BASE}/{cfg.state.lower()}/", "license": "ODbL-1.0"},
        "by_category": by_category,
    }
