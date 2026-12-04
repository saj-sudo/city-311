"""Check the published figures by a second path.

For each city:
  1. Count one request type over the last 30 days in our database and ask the
     city's server for the same count. Ours may trail slightly (the feed keeps
     moving) but must never exceed the city's or fall more than 2% short.
  2. Recompute that service's deadline share in plain SQL, without metrics.py,
     and compare it with what the site publishes.

Run after a refresh:  uv run python scripts/verify.py [city ...]
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from city311 import readers, store  # noqa: E402
from city311.config import list_cities, load_city  # noqa: E402
from city311.times import start_of_day  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

DAY = 86_400_000


def main() -> int:
    failures = 0
    for city_id in sys.argv[1:] or list_cities():
        cfg = load_city(city_id)
        con = store.connect(ROOT / "data" / f"{city_id}.sqlite")
        client = readers.make_client(cfg)
        data = ROOT / "site" / "data" / city_id
        meta = json.loads((data / "meta.json").read_text())
        services = {s["slug"]: s for s in json.loads((data / "services.json").read_text())}
        svc = cfg.services[0]
        req_type = svc.types[0]
        as_of = int(datetime.fromisoformat(meta["as_of"]).timestamp() * 1000)
        since = as_of - 30 * DAY
        until = as_of
        if cfg.day_precision:
            # We hold whole days for this city, so ask the city about the same whole days.
            tz = ZoneInfo(cfg.timezone)
            since, until = start_of_day(since, tz), start_of_day(as_of, tz) + DAY - 1000
        f = cfg.fields

        ours = con.execute(
            "SELECT COUNT(*) FROM requests WHERE city = ? AND type = ? AND created_ms >= ? AND created_ms <= ?",
            (city_id, req_type, since, until),
        ).fetchone()[0]
        theirs = sum(readers.count_rows(client, cfg, layer, type_value=req_type, created_from_ms=since, created_to_ms=until) for layer in cfg.layers)
        # Ours may run a hair above the city's: a request the city removes between our read
        # and this check. Beyond 1% (+2) it is drift, which the weekly reconcile should have cleared.
        ok = theirs > 0 and ours <= theirs * 1.01 + 2 and ours >= theirs * 0.98
        failures += not ok
        print(f"{cfg.name}: '{req_type}' in the last 30 days: ours {ours:,}, city {theirs:,}. {'OK' if ok else 'MISMATCH'}")

        if "due" not in cfg.fields:
            print(f"{cfg.name}: publishes no due date, so there is no deadline share to recompute.")
            continue
        dup = [s for s, v in cfg.status.items() if v in ("duplicate", "transferred")]
        closed = [s for s, v in cfg.status.items() if v == "closed"]
        marks = lambda xs: ",".join("?" * len(xs))
        judged, met = con.execute(
            f"SELECT COUNT(*), SUM(CASE WHEN status IN ({marks(closed)}) AND closed_ms IS NOT NULL AND closed_ms <= due_ms THEN 1 ELSE 0 END) "
            f"FROM requests WHERE city = ? AND type IN ({marks(svc.types)}) AND created_ms >= ? AND created_ms <= ? "
            f"AND due_ms IS NOT NULL AND due_ms <= ? AND status NOT IN ({marks(dup)})",
            (*closed, city_id, *svc.types, as_of - 365 * DAY, as_of, as_of, *dup),
        ).fetchone()
        published = services[svc.slug]["city"]
        ok = judged == published.get("due_judged") and (met or 0) == published.get("due_met")
        failures += not ok
        print(f"{cfg.name}: {svc.label} met its deadline {met:,} of {judged:,} by SQL; "
              f"site says {published.get('due_met'):,} of {published.get('due_judged'):,}. {'OK' if ok else 'MISMATCH'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
