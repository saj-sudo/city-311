"""Write the site's data files. Aggregates only: no request-level rows leave the pipeline."""
from __future__ import annotations

import csv
import json
from pathlib import Path

CSV_COLUMNS = [
    "city", "area", "service", "requests", "duplicates", "median_days", "median_low", "median_high",
    "p90_days", "city_due_days", "judged_against_due_date", "met_due_date", "share_on_time",
    "closed", "fixed", "closed_without_work", "closed_no_detail", "transferred", "still_open", "open_past_due",
]


def _csv_row(city: str, area: str, service: str, st: dict) -> list:
    g = st.get
    return [
        city, area, service, st["n"], st["duplicates"], g("median_days"), g("median_lo"), g("median_hi"),
        g("p90_days"), g("promised_days"), g("due_judged"), g("due_met"), g("on_time"),
        g("closed"), g("fixed"), g("no_action"), g("unspecified"), g("transferred"), g("open"), g("open_past_due"),
    ]


def write_city(result: dict, data_dir: Path, public_dir: Path) -> list[Path]:
    city = result["meta"]["city"]
    out_dir = data_dir / city
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name in ("meta", "services", "areas", "equity", "shapes", "agencies", "funding"):
        path = out_dir / f"{name}.json"
        if name == "funding" and "funding" not in result:
            continue  # not read this run: keep whatever was published last
        if result.get(name) is None:
            path.unlink(missing_ok=True)  # a city without this view must not keep a stale file
            continue
        path.write_text(json.dumps(result[name], ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
        written.append(path)

    # The download carries the same figures as the pages, suppressed groups left out.
    public_dir.mkdir(parents=True, exist_ok=True)
    csv_path = public_dir / f"{city}-fix-times.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(CSV_COLUMNS)
        for s in result["services"]:
            if not s["city"]["suppressed"]:
                w.writerow(_csv_row(city, "(citywide)", s["slug"], s["city"]))
        for a in result["areas"]:
            for slug, st in a["services"].items():
                if not st["suppressed"]:
                    w.writerow(_csv_row(city, a["name"], slug, st))
    written.append(csv_path)
    return written
