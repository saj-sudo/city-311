"""Look at a candidate city's 311 feed before any city file is written.

    uv run python scripts/probe_city.py data.cincinnati-oh.gov gcej-gmiw --created date_created --type sr_type_desc
    uv run python scripts/probe_city.py arcgis https://services3.arcgis.com/.../FeatureServer/0 --created requested_datetime --type service_name
    uv run python scripts/probe_city.py opendatasoft https://data.longbeach.gov/api/explore/v2.1/catalog/datasets/service-requests --created createddate --type type

Asks the portal only for metadata, counts and group-bys. No request rows, addresses
or coordinates are downloaded. Prints what docs/sources/census.md records: publisher,
licence, freshness, the columns, how full the ones we need are, and the busiest types.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone

import httpx

UA = "city311-probe (+https://github.com/saj-sudo/city-311)"


def get(client: httpx.Client, url: str, **params) -> object:
    r = client.get(url, params=params)
    r.raise_for_status()
    return r.json()


def arcgis(client: httpx.Client, args) -> int:
    """The same questions asked of an ArcGIS layer: metadata, counts and grouped counts only."""
    layer = args.dataset
    meta = get(client, layer, f="json")
    print(f"{meta.get('name')}\n  page limit: {meta.get('maxRecordCount')}\n  copyright text: {meta.get('copyrightText') or 'NOT STATED'}")
    print("  columns: " + ", ".join(f"{f['name']}({f['type'].replace('esriFieldType', '')})" for f in meta.get("fields", [])))
    if not args.created:
        return 0

    def stats(where: str, spec: list[dict], group: str | None = None) -> list[dict]:
        params = {"where": where, "outStatistics": json.dumps(spec), "f": "json"}
        if group:
            params.update(groupByFieldsForStatistics=group, orderByFields="n DESC")
        body = get(client, f"{layer}/query", **params)
        if "error" in body:
            raise SystemExit(f"  the server refused a grouped count: {body['error']}")
        return [f["attributes"] for f in body.get("features", [])]

    count = [{"statisticType": "count", "onStatisticField": args.created, "outStatisticFieldName": "n"}]
    span = stats("1=1", count + [{"statisticType": s, "onStatisticField": args.created, "outStatisticFieldName": s} for s in ("min", "max")])[0]
    day = lambda ms: datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
    since = (datetime.now(timezone.utc) - timedelta(days=396)).strftime("%Y-%m-%d 00:00:00")
    recent = f"{args.created} >= TIMESTAMP '{since}'"
    n13 = stats(recent, count)[0]["n"]
    print(f"\n  all rows: {span['n']:,}; oldest {day(span['min'])}, newest {day(span['max'])}\n  last 13 months: {n13:,} rows")
    for col in args.check:
        filled = stats(f"({recent}) AND {col} IS NOT NULL", count)[0]["n"]
        print(f"  {col}: {filled / max(n13, 1):.1%} filled")
    for col in [*args.values, *([args.type] if args.type else [])]:
        rows = stats(recent, count, col)
        print(f"\n  {col} ({len(rows)} values{', busiest first' if col == args.type else ''}):")
        for r in rows[: 70 if col == args.type else 80]:
            print(f"    {r['n']:>8,}  {r.get(col)}")
    return 0


def opendatasoft(client: httpx.Client, args) -> int:
    """The same questions asked of an OpenDataSoft dataset: metadata, counts and grouped counts only."""
    base = args.dataset.rstrip("/")
    meta = get(client, base)
    m = meta.get("metas", {}).get("default", {})
    print(f"{m.get('title')}\n  publisher: {m.get('publisher')}\n  licence: {m.get('license') or 'NOT STATED'}\n  modified: {m.get('modified')}")
    print("  columns: " + ", ".join(f"{f['name']}({f['type']})" for f in meta.get("fields", [])))
    if not args.created:
        return 0

    def ask(select: str, where: str = "", group: str = "") -> list[dict]:
        params = {"select": select, "limit": 100}
        if where:
            params["where"] = where
        if group:
            params.update(group_by=group, order_by="n desc")
        return get(client, f"{base}/records", **params)["results"]

    since = (datetime.now(timezone.utc) - timedelta(days=396)).strftime("%Y-%m-%dT00:00:00Z")
    recent = f"{args.created} >= date'{since}'"
    top = ask(f"max({args.created}) as newest, min({args.created}) as oldest, count(*) as n")[0]
    n13 = ask("count(*) as n", recent)[0]["n"]
    print(f"\n  all rows: {top['n']:,}; oldest {str(top['oldest'])[:10]}, newest {str(top['newest'])[:19]}\n  last 13 months: {n13:,} rows")
    for col in args.check:
        filled = ask("count(*) as n", f"({recent}) AND {col} IS NOT NULL")[0]["n"]
        print(f"  {col}: {filled / max(n13, 1):.1%} filled")
    for col in [*args.values, *([args.type] if args.type else [])]:
        rows = ask(f"{col} as v, count(*) as n", recent, col)
        print(f"\n  {col} ({len(rows)} values{', busiest first' if col == args.type else ''}):")
        for r in rows:
            print(f"    {r['n']:>8,}  {r.get('v')}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("domain", help="a Socrata domain, or the word arcgis or opendatasoft")
    p.add_argument("dataset", help="a Socrata dataset id, an ArcGIS layer URL, or an OpenDataSoft dataset API URL")
    p.add_argument("--created", help="created-date column; without it only the columns are listed")
    p.add_argument("--type", help="request-type column")
    p.add_argument("--check", nargs="*", default=[], help="columns to report fill and distinct values for")
    p.add_argument("--values", nargs="*", default=[], help="columns whose every value should be listed (status, area)")
    args = p.parse_args()

    with httpx.Client(timeout=90, headers={"User-Agent": UA}, follow_redirects=True) as client:
        if args.domain == "arcgis":
            return arcgis(client, args)
        if args.domain == "opendatasoft":
            return opendatasoft(client, args)
        meta = get(client, f"https://{args.domain}/api/views/{args.dataset}.json")
        print(f"{meta['name']}\n  publisher: {meta.get('attribution')}\n  licence: {(meta.get('license') or {}).get('name') or meta.get('licenseId') or 'NOT STATED'}")
        print(f"  rows last updated: {datetime.fromtimestamp(meta.get('rowsUpdatedAt', 0), tz=timezone.utc):%Y-%m-%d}")
        print("  columns: " + ", ".join(f"{c['fieldName']}({c['dataTypeName']})" for c in meta["columns"]))
        if not args.created:
            return 0

        res = f"https://{args.domain}/resource/{args.dataset}.json"
        since = (datetime.now(timezone.utc) - timedelta(days=396)).strftime("%Y-%m-%dT00:00:00")
        recent = f"{args.created} >= '{since}'"
        top = get(client, res, **{"$select": f"max({args.created}) as newest, min({args.created}) as oldest, count(*) as n"})[0]
        n13 = int(get(client, res, **{"$select": "count(*) as n", "$where": recent})[0]["n"])
        print(f"\n  all rows: {int(top['n']):,}; oldest {top['oldest'][:10]}, newest {top['newest'][:19]}")
        print(f"  last 13 months: {n13:,} rows")
        for col in args.check:
            row = get(client, res, **{"$select": f"count({col}) as filled, count(distinct {col}) as kinds", "$where": recent})[0]
            print(f"  {col}: {int(row['filled']) / max(n13, 1):.1%} filled, {int(row['kinds']):,} distinct values")
        for col in args.values:
            rows = get(client, res, **{"$select": f"{col} as v, count(*) as n", "$where": recent, "$group": col, "$order": "n desc", "$limit": 80})
            print(f"\n  {col} ({len(rows)} values):")
            for r in rows:
                print(f"    {int(r['n']):>8,}  {r.get('v')}")
        if args.type:
            rows = get(client, res, **{"$select": f"{args.type} as v, count(*) as n", "$where": recent, "$group": args.type, "$order": "n desc", "$limit": 60})
            print(f"\n  busiest {args.type} values:")
            for r in rows:
                print(f"    {int(r['n']):>8,}  {r.get('v')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
