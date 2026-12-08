"""Command line: city311 fetch | build | run | check."""
from __future__ import annotations

import argparse
import json
import sys

import httpx
from datetime import datetime, timezone
from pathlib import Path

from . import export, fetch, funding, metrics, people, store
from .arcgis import SourceError
from .config import ConfigError, list_cities, load_city

ROOT = Path(__file__).resolve().parents[2]
DB_DIR = ROOT / "data"
DATA_DIR = ROOT / "site" / "data"
PUBLIC_DIR = ROOT / "site" / "public" / "data"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="city311", description="How long 311 fixes take, against the city's own due dates.")
    p.add_argument("command", choices=["fetch", "build", "run", "check"], help="fetch = download; build = compute and write site data; run = both; check = fail if any city's data is stale")
    p.add_argument("cities", nargs="*", help="city ids (default: every city in pipeline/cities)")
    p.add_argument("--db", type=Path, default=None, help="one database for every city named (default: data/<city>.sqlite each)")
    p.add_argument("--full", action="store_true", help="re-read every row instead of only recent changes")
    p.add_argument("--reconcile", action="store_true", help="re-read the last 35 days and drop stored rows the city no longer returns (also runs on Sundays)")
    args = p.parse_args(argv)

    try:
        cities = [load_city(c) for c in (args.cities or list_cities())]
        if args.command == "check":
            return check(cities)
        failed = []
        for cfg in cities:
            con = store.connect(args.db or DB_DIR / f"{cfg.id}.sqlite")
            # Each city stands alone: a status one city has not explained must not hold back the rest.
            try:
                if args.command in ("fetch", "run"):
                    print(f"Fetching {cfg.name}...")
                    summary = fetch.fetch_city(cfg, con, full=args.full, reconcile=args.reconcile or datetime.now(timezone.utc).weekday() == 6)
                    print(f"  {summary['mode']} fetch: {summary['rows_read']:,} rows read, rejected {summary['rejected'] or 'none'}")
                    if cfg.people:
                        print(f"  {people.refresh(cfg, con, 'people', people.fetch_people)}")
                    if cfg.boundaries:
                        print(f"  {people.refresh(cfg, con, 'boundaries', people.fetch_boundaries)}")
                if args.command in ("build", "run"):
                    result = metrics.build(cfg, con, people=people.load_people(cfg, con), shapes=people.shapes_svg(cfg, con))
                    grants = funding.fetch_funding(cfg)
                    if grants or not cfg.state or not any(s.funding for s in cfg.services):
                        result["funding"] = grants
                    for path in export.write_city(result, DATA_DIR, PUBLIC_DIR):
                        print(f"  wrote {path.relative_to(ROOT)}")
                    m = result["meta"]
                    for slug, share in metrics.handed_on(result):
                        note = "has a written caution" if slug in (cfg.notes or {}).get("services", {}) else "gets a caution by rule"
                        print(f"  {slug}: {share:.0%} of requests handed on; {note}")
                    print(f"  {cfg.name}: newest request {m['newest_request']}, {m['rows_covered']:,} of {m['rows_in_window']:,} recent requests are in a covered service")
            except (SourceError, metrics.UnmappedError, RuntimeError, httpx.HTTPError) as e:
                failed.append(cfg.name)
                print(f"\n{cfg.name} was not updated and keeps its last published figures: {e}\n", file=sys.stderr)
        if failed:
            print(f"Stopped with {len(failed)} city not updated: {', '.join(failed)}.", file=sys.stderr)
            return 1
    except ConfigError as e:
        print(f"\nStopped: {e}", file=sys.stderr)
        return 1
    return 0


def check(cities) -> int:
    """Read the published meta files and say plainly whether each city's feed is current."""
    stale = 0
    for cfg in cities:
        path = DATA_DIR / cfg.id / "meta.json"
        if not path.exists():
            print(f"{cfg.name}: no published data yet.")
            stale += 1
            continue
        newest = datetime.fromisoformat(json.loads(path.read_text())["newest_request"])
        age = (datetime.now(timezone.utc) - newest).days
        ok = age <= cfg.stale_after_days
        stale += not ok
        print(f"{cfg.name}: newest request is {age} day(s) old. {'OK' if ok else 'STALE: the city feed may have stalled.'}")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
