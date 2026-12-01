"""Check the published figures by a second path.

For each city:
  1. Count one request type over the last 30 days in our database and ask the
     city's server for the same count. Ours may trail slightly (the feed keeps
     moving) but must never exceed the city's or fall more than 2% short.
  2. Recompute that service's deadline share in plain SQL, without metrics.py,
     and compare it with what the site publishes.

Run after a refresh:  uv run python scripts/verify.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from city311 import arcgis, store  # noqa: E402
from city311.config import list_cities, load_city  # noqa: E402
from city311.fetch import arcgis_timestamp  # noqa: E402

DAY = 86_400_000


def main() -> int:
    con = store.connect(ROOT / "data" / "city311.sqlite")
    client = arcgis.make_client()
    failures = 0
    for city_id in list_cities():
        cfg = load_city(city_id)
        data = ROOT / "site" / "data" / city_id
        meta = json.loads((data / "meta.json").read_text())
        services = {s["slug"]: s for s in json.loads((data / "services.json").read_text())}
        svc = cfg.services[0]
        req_type = svc.types[0]
        as_of = int(datetime.fromisoformat(meta["as_of"]).timestamp() * 1000)
        since = as_of - 30 * DAY
        f = cfg.fields

        ours = con.execute(
            "SELECT COUNT(*) FROM requests WHERE city = ? AND type = ? AND created_ms >= ? AND created_ms <= ?",
            (city_id, req_type, since, as_of),
        ).fetchone()[0]
        quoted = req_type.replace("'", "''")
        where = (f"({cfg.where}) AND {f['type']} = '{quoted}' AND {f['created']} >= TIMESTAMP '{arcgis_timestamp(since)}' "
                 f"AND {f['created']} <= TIMESTAMP '{arcgis_timestamp(as_of)}'")
        theirs = sum(arcgis.count_rows(client, layer, where) for layer in cfg.layers)
        ok = theirs > 0 and ours <= theirs and ours >= theirs * 0.98
        failures += not ok
        print(f"{cfg.name}: '{req_type}' in the last 30 days: ours {ours:,}, city {theirs:,}. {'OK' if ok else 'MISMATCH'}")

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
