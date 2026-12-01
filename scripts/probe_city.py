"""Look at a candidate city's Socrata 311 dataset before any city file is written.

    uv run python scripts/probe_city.py data.cincinnati-oh.gov gcej-gmiw --created date_created --type sr_type_desc

Asks the portal only for metadata, counts and group-bys. No request rows, addresses
or coordinates are downloaded. Prints what docs/sources/census.md records: publisher,
licence, freshness, the columns, how full the ones we need are, and the busiest types.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta, timezone

import httpx

UA = "city311-probe (+https://github.com/saj-sudo/city-311)"


def get(client: httpx.Client, url: str, **params) -> object:
    r = client.get(url, params=params)
    r.raise_for_status()
    return r.json()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("domain")
    p.add_argument("dataset")
    p.add_argument("--created", help="created-date column; without it only the columns are listed")
    p.add_argument("--type", help="request-type column")
    p.add_argument("--check", nargs="*", default=[], help="columns to report fill and distinct values for")
    p.add_argument("--values", nargs="*", default=[], help="columns whose every value should be listed (status, area)")
    args = p.parse_args()

    with httpx.Client(timeout=90, headers={"User-Agent": UA}) as client:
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
