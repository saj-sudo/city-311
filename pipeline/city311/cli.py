"""Command line: city311 fetch | build | run | check."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import export, fetch, metrics, store
from .arcgis import SourceError
from .config import ConfigError, list_cities, load_city

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "city311.sqlite"
DATA_DIR = ROOT / "site" / "data"
PUBLIC_DIR = ROOT / "site" / "public" / "data"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="city311", description="How long 311 fixes take, against the city's own due dates.")
    p.add_argument("command", choices=["fetch", "build", "run"], help="fetch = download; build = compute and write site data; run = both")
    p.add_argument("cities", nargs="*", help="city ids (default: every city in pipeline/cities)")
    p.add_argument("--db", type=Path, default=DEFAULT_DB)
    p.add_argument("--full", action="store_true", help="re-read every row instead of only recent changes")
    args = p.parse_args(argv)

    try:
        cities = [load_city(c) for c in (args.cities or list_cities())]
        con = store.connect(args.db)
        for cfg in cities:
            if args.command in ("fetch", "run"):
                print(f"Fetching {cfg.name}...")
                summary = fetch.fetch_city(cfg, con, full=args.full)
                print(f"  {summary['mode']} fetch: {summary['rows_read']:,} rows read, rejected {summary['rejected'] or 'none'}")
            if args.command in ("build", "run"):
                result = metrics.build(cfg, con)
                for path in export.write_city(result, DATA_DIR, PUBLIC_DIR):
                    print(f"  wrote {path.relative_to(ROOT)}")
                m = result["meta"]
                print(f"  {cfg.name}: newest request {m['newest_request']}, {m['rows_covered']:,} of {m['rows_in_window']:,} recent requests are in a covered service")
    except (ConfigError, SourceError, metrics.UnmappedError, RuntimeError) as e:
        print(f"\nStopped: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
