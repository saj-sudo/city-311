"""Who lives where, and the outline of each area, from the city's own boundary layer.

Baltimore publishes 2020 Census counts on its Neighborhood Statistical Area
layer, so residents, race and renter figures come straight from the city with
no estimation on our side. Outlines are simplified for drawing and projected to
flat SVG paths; they are public boundaries, not request locations.
"""
from __future__ import annotations

import json
import math
import sqlite3
import time
from datetime import datetime, timezone

import httpx

from . import arcgis, net, shapefile
from .net import SourceError
from .config import CityConfig
from .metrics import slugify

SCHEMA = """
CREATE TABLE IF NOT EXISTS area_people (city TEXT NOT NULL, area TEXT NOT NULL, counts TEXT NOT NULL, PRIMARY KEY (city, area));
CREATE TABLE IF NOT EXISTS area_shapes (city TEXT NOT NULL, area TEXT NOT NULL, rings TEXT NOT NULL, PRIMARY KEY (city, area));
CREATE TABLE IF NOT EXISTS extras_read (city TEXT NOT NULL, what TEXT NOT NULL, read_ms INTEGER NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (city, what));
"""

# Outlines and census tables change once a decade, not daily. Reading them every day only adds
# chances for a busy server to fail the whole city (Long Beach's outline layer answered 429).
REREAD_AFTER_MS = 7 * 24 * 3600 * 1000


def refresh(cfg: CityConfig, con: sqlite3.Connection, what: str, fetcher, *, now_ms: int | None = None) -> str:
    """Re-read outlines or resident counts once a week, keeping the stored copy if a read fails."""
    con.executescript(SCHEMA)
    now_ms = now_ms if now_ms is not None else int(time.time() * 1000)
    held = con.execute("SELECT read_ms, n FROM extras_read WHERE city = ? AND what = ?", (cfg.id, what)).fetchone()
    if held and held[1] and now_ms - held[0] < REREAD_AFTER_MS:
        return f"{what}: {held[1]} areas, kept from {datetime.fromtimestamp(held[0] / 1000, timezone.utc):%Y-%m-%d}"
    try:
        n = fetcher(cfg, con)
    except (SourceError, httpx.HTTPError, ValueError) as e:
        if held and held[1]:
            return f"{what}: could not be read, so the copy from {datetime.fromtimestamp(held[0] / 1000, timezone.utc):%Y-%m-%d} is kept ({e})"
        raise
    con.execute("INSERT OR REPLACE INTO extras_read VALUES (?, ?, ?, ?)", (cfg.id, what, now_ms, n))
    con.commit()
    return f"{what}: {n} areas read"


def fetch_people(cfg: CityConfig, con: sqlite3.Connection, client: httpx.Client | None = None) -> int:
    """Download counts and outlines for every area. Returns how many areas were stored."""
    if not cfg.people:
        return 0
    con.executescript(SCHEMA)
    if cfg.people.get("kind") == "table":
        return fetch_people_table(cfg, con, client)
    own = client is None
    client = client or arcgis.make_client()
    p = cfg.people
    try:
        body = arcgis._get(
            client,
            f"{p['url']}/query",
            {
                "where": "1=1",
                "outFields": ",".join([p["name_field"], *p["counts"].values()]),
                "returnGeometry": "true",
                "outSR": 4326,
                "maxAllowableOffset": 0.0004,  # about 40 metres: plenty for a small map
                "geometryPrecision": 5,
                "f": "json",
            },
        )
    finally:
        if own:
            client.close()
    n = 0
    for feat in body.get("features", []):
        a = feat["attributes"]
        name = " ".join(str(a[p["name_field"]]).split())
        counts = {ours: a.get(theirs) for ours, theirs in p["counts"].items()}
        con.execute("INSERT OR REPLACE INTO area_people VALUES (?, ?, ?)", (cfg.id, name, json.dumps(counts)))
        rings = (feat.get("geometry") or {}).get("rings") or []
        con.execute("INSERT OR REPLACE INTO area_shapes VALUES (?, ?, ?)", (cfg.id, name, json.dumps(rings)))
        n += 1
    con.commit()
    return n


def fetch_people_table(cfg: CityConfig, con: sqlite3.Connection, client: httpx.Client | None = None) -> int:
    """Resident counts from a plain table the city publishes (one row per area), with no outlines.

    Area names are matched without regard to capitals, because the census table and the request
    feed rarely agree on them. An area the table does not name simply has no counts.
    """
    p = cfg.people
    own = client is None
    client = client or arcgis.make_client()
    try:
        rows = net.call(client, p["url"], p.get("params", {}), net.json_ok(p["url"]))
    finally:
        if own:
            client.close()
    plain = lambda text: "".join(ch for ch in str(text).upper() if ch.isalnum())  # "O'Hare" and "OHARE" are one place
    known = {plain(name): name for name in cfg.area_aliases.values() if name}
    n = 0
    for row in rows:
        name = known.get(plain(row.get(p["name_field"], "")))
        if not name:
            continue
        counts = {}
        for ours, theirs in p["counts"].items():
            try:
                counts[ours] = round(float(row[theirs]))
            except (KeyError, TypeError, ValueError):
                counts[ours] = None
        con.execute("INSERT OR REPLACE INTO area_people VALUES (?, ?, ?)", (cfg.id, name, json.dumps(counts)))
        n += 1
    con.commit()
    return n


def _thin(ring: list, step: float = 0.0003) -> list:
    """Drop points closer than about 30 metres to the last one kept. Plenty for a small map."""
    if len(ring) < 8:
        return ring
    kept = [ring[0]]
    for pt in ring[1:-1]:
        if abs(pt[0] - kept[-1][0]) + abs(pt[1] - kept[-1][1]) >= step:
            kept.append(pt)
    kept.append(ring[-1])
    return kept if len(kept) >= 4 else ring


def fetch_boundaries(cfg: CityConfig, con: sqlite3.Connection, client: httpx.Client | None = None) -> int:
    """Download area outlines only (no resident counts) from the city's boundary layer.

    Used for cities whose boundary layer carries no Census counts. Outlines are public
    lines on a map; nothing about any request is involved.
    """
    b = cfg.boundaries
    if not b:
        return 0
    con.executescript(SCHEMA)
    own = client is None
    client = client or arcgis.make_client()
    try:
        if b.get("kind") == "shapefile_zip":
            def blob(r: httpx.Response) -> bytes:
                net.give_up_on(r, b["url"])
                if r.status_code != 200 or not r.content.startswith(b"PK"):
                    raise net.Retry(f"HTTP {r.status_code}, not a zip")
                return r.content
            feats = shapefile.read_zip(net.call(client, b["url"], None, blob), b["name_field"])
        elif b.get("kind", "arcgis") == "geojson":
            body = net.call(client, b["url"], None, net.json_ok(b["url"]))
            feats = [(f.get("properties") or {}, f.get("geometry") or {}) for f in body.get("features", [])]
        else:
            body = arcgis._get(client, f"{b['url']}/query", {
                "where": b.get("where", "1=1"), "outFields": b["name_field"], "returnGeometry": "true", "outSR": 4326,
                "maxAllowableOffset": 0.0003, "geometryPrecision": 5, "f": "geojson",
            })
            feats = [(f.get("properties") or {}, f.get("geometry") or {}) for f in body.get("features", [])]
    finally:
        if own:
            client.close()
    # Some layers draw one area as several features (Cincinnati's East End is three). Their rings are joined.
    by_name: dict[str, list] = {}
    for props, geom in feats:
        raw = props.get(b["name_field"])
        if raw is None or not geom.get("coordinates"):
            continue
        key = " ".join(str(raw).split())
        # A layer that names areas by number is matched to the feed through the same aliases.
        name = cfg.area_aliases.get(key) or b.get("name_format", "{}").format(key)
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        by_name.setdefault(name, []).extend([[round(x, 5), round(y, 5)] for x, y, *_ in _thin(ring)] for poly in polys for ring in poly)
    for name, rings in by_name.items():
        con.execute("INSERT OR REPLACE INTO area_shapes VALUES (?, ?, ?)", (cfg.id, name, json.dumps(rings)))
    con.commit()
    return len(by_name)


def load_people(cfg: CityConfig, con: sqlite3.Connection) -> dict[str, dict]:
    con.executescript(SCHEMA)
    return {r[0]: json.loads(r[1]) for r in con.execute("SELECT area, counts FROM area_people WHERE city = ?", (cfg.id,))}


def shapes_svg(cfg: CityConfig, con: sqlite3.Connection, width: int = 600) -> dict | None:
    """Area outlines as SVG path strings in one shared frame."""
    con.executescript(SCHEMA)
    rows = [(r[0], json.loads(r[1])) for r in con.execute("SELECT area, rings FROM area_shapes WHERE city = ?", (cfg.id,))]
    rows = [(name, rings) for name, rings in rows if rings]
    if not rows:
        return None
    pts = [pt for _, rings in rows for ring in rings for pt in ring]
    min_x, max_x = min(p[0] for p in pts), max(p[0] for p in pts)
    min_y, max_y = min(p[1] for p in pts), max(p[1] for p in pts)
    # A degree of longitude is narrower than a degree of latitude away from the equator.
    squeeze = math.cos(math.radians((min_y + max_y) / 2))
    scale = width / ((max_x - min_x) * squeeze)
    height = round((max_y - min_y) * scale)
    paths = {}
    for name, rings in rows:
        d = []
        for ring in rings:
            xy = [f"{(x - min_x) * squeeze * scale:.1f} {(max_y - y) * scale:.1f}" for x, y in ring]
            d.append("M" + "L".join(xy) + "Z")
        paths[slugify(name)] = "".join(d)
    # `proj` lets a browser place a latitude and longitude in this same frame, so "which area
    # am I in?" can be answered on the visitor's own device: x = (lon - min_lon) * kx, y = (max_lat - lat) * ky.
    return {
        "width": width, "height": height, "paths": paths,
        "names": {slugify(name): name for name, _ in rows},
        "proj": {"min_lon": min_x, "max_lat": max_y, "kx": round(squeeze * scale, 4), "ky": round(scale, 4)},
    }
