"""List the outcome phrases a city uses, and which the city file does not yet explain.

    uv run python scripts/outcome_phrases.py nyc            # unmapped phrases, most common first
    uv run python scripts/outcome_phrases.py nyc --all      # every phrase, with what it is mapped to

Reads the city's local database (data/<city>.sqlite), so run a fetch first. Only closed requests in
the services the city file covers are counted, which is what the unmapped-outcome guard counts.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from city311 import store  # noqa: E402
from city311.config import load_city  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("city")
    p.add_argument("--all", action="store_true", help="list mapped phrases too")
    p.add_argument("--limit", type=int, default=400)
    args = p.parse_args()

    cfg = load_city(args.city)
    con = store.connect(ROOT / "data" / f"{args.city}.sqlite")
    closed = [s for s, v in cfg.status.items() if v == "closed"]
    covered = set(cfg.type_to_service)
    counts: Counter[str] = Counter()
    for r in con.execute(f"SELECT type, outcome FROM requests WHERE city = ? AND status IN ({','.join('?' * len(closed))})", (args.city, *closed)):
        if r["type"] in covered:
            counts[r["outcome"] or ""] += 1
    total = sum(counts.values())
    mapped = lambda phrase: cfg.outcome.get(phrase) or cfg.outcome_state.get(phrase)
    unmapped = sum(n for phrase, n in counts.items() if phrase and not mapped(phrase))
    print(f"{cfg.name}: {total:,} closed requests in covered services, {len(counts):,} distinct phrases.")
    print(f"Blank: {counts.get('', 0) / max(total, 1):.1%}. Not yet mapped: {unmapped / max(total, 1):.2%} "
          f"(the city stops updating above {cfg.max_unmapped_outcome_share:.1%}).\n")
    for phrase, n in counts.most_common(args.limit):
        if not phrase or (mapped(phrase) and not args.all):
            continue
        print(f"{n:>8,}  {mapped(phrase) or 'UNMAPPED':12}  {phrase}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
