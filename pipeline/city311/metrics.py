"""Turn requests into the numbers the site shows.

For each service, citywide and per area, over the last 12 months of requests:

  typical fix time   Kaplan-Meier median days from filed to closed
  slow end           days by which 9 in 10 had closed
  kept its date      share closed on or before the city's own due date
  how it closed      fixed / closed without the work / closed with no detail

Rules that keep the numbers honest:
  * Duplicates are set aside and counted separately. They are not a second fix.
  * A transfer to another system ends our view of the request without a fix, so
    it counts as "still waiting when last seen", not as closed.
  * Only requests whose due date has passed are judged. Still open after it counts as missed.
  * Any group with fewer than MIN_N requests is reported as "not enough to say".
"""
from __future__ import annotations

import re
import sqlite3
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .config import CityConfig
from .survival import km_curve, quantile, quantile_interval, wilson

MIN_N = 30
# "By day N, this share had closed": the days the site draws the curve at.
CURVE_DAYS = (1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120, 180, 270, 365)
WINDOW_DAYS = 365
DAY_MS = 24 * 3600 * 1000
# Unrecognised outcome text is tolerated up to this share of closed requests, then the run stops.
MAX_UNMAPPED_OUTCOME_SHARE = 0.005


class UnmappedError(RuntimeError):
    """The city used a value its config file does not explain."""


@dataclass(frozen=True)
class Req:
    service: str
    area: str | None
    created_ms: int
    due_ms: int | None
    closed_ms: int | None
    state: str  # open | closed | duplicate | transferred
    outcome: str  # fixed | no_action | unspecified  (only meaningful when state == closed)
    agency: str | None = None


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def load_requests(cfg: CityConfig, con: sqlite3.Connection, as_of_ms: int, start_ms: int | None = None, end_ms: int | None = None) -> tuple[list[Req], dict]:
    """Read the window, apply the city's mapping tables, and report what didn't map."""
    start = as_of_ms - WINDOW_DAYS * DAY_MS if start_ms is None else start_ms
    type_to_service = cfg.type_to_service
    unknown_status: Counter[str] = Counter()
    unknown_outcome: Counter[str] = Counter()
    reqs: list[Req] = []
    in_window = closed_total = 0
    for r in con.execute(
        "SELECT type, area, created_ms, due_ms, closed_ms, status, outcome, agency FROM requests "
        "WHERE city = ? AND created_ms >= ? AND created_ms <= ?",
        (cfg.id, start, as_of_ms if end_ms is None else end_ms),
    ):
        in_window += 1
        service = type_to_service.get(r["type"])
        if service is None:
            continue
        state = cfg.status.get(r["status"] or "")
        if state is None:
            unknown_status[r["status"] or "(blank)"] += 1
            continue
        outcome = cfg.status_outcome.get(r["status"] or "", "unspecified")
        if state == "closed":
            closed_total += 1
            if r["outcome"] in cfg.outcome_state:
                # The city files a duplicate or a hand-off as an ordinary closure and says so only here.
                state = cfg.outcome_state[r["outcome"]]
                closed_total -= 1
            elif r["outcome"]:
                mapped = cfg.outcome.get(r["outcome"])
                if mapped is None:
                    unknown_outcome[r["outcome"]] += 1
                elif mapped != "in_progress":
                    outcome = mapped
        closed_ms = r["closed_ms"]
        if state == "closed" and closed_ms is None:
            # Marked closed with no close date: we can't time it, so treat it as last seen open.
            state = "open"
        reqs.append(Req(service, r["area"], r["created_ms"], r["due_ms"], closed_ms, state, outcome, r["agency"]))

    if unknown_status:
        raise UnmappedError(
            f"{cfg.name} used statuses that pipeline/cities/{cfg.id}.toml does not explain: "
            f"{dict(unknown_status)}. Add each one to [status] and run again."
        )
    if closed_total and sum(unknown_outcome.values()) / closed_total > cfg.max_unmapped_outcome_share:
        raise UnmappedError(
            f"{cfg.name}: {sum(unknown_outcome.values()):,} closed requests carry outcomes missing from "
            f"[outcome] in pipeline/cities/{cfg.id}.toml: {dict(unknown_outcome.most_common(10))}."
        )
    return reqs, {"rows_in_window": in_window, "rows_covered": len(reqs), "unmapped_outcomes": dict(unknown_outcome)}


def summarize(reqs: list[Req], as_of_ms: int) -> dict:
    """All the figures for one group of requests."""
    dups = sum(1 for r in reqs if r.state == "duplicate")
    real = [r for r in reqs if r.state != "duplicate"]
    out = {"n": len(real), "duplicates": dups, "suppressed": len(real) < MIN_N}
    if out["suppressed"]:
        return out

    durations, events = [], []
    for r in real:
        if r.state == "closed":
            durations.append((r.closed_ms - r.created_ms) / DAY_MS)
            events.append(True)
        else:
            # Open: watched until now. Transferred: watched until it left this system.
            end = r.closed_ms if (r.state == "transferred" and r.closed_ms) else as_of_ms
            durations.append(max(0.0, (end - r.created_ms) / DAY_MS))
            events.append(False)
    curve = km_curve(durations, events)
    med = quantile(curve, 0.5)
    lo, hi = quantile_interval(curve, 0.5)
    p90 = quantile(curve, 0.9)
    # Share closed by each checkpoint, stopping where we have not watched long enough to know.
    watched = max(durations)
    done_by = []
    for day in CURVE_DAYS:
        if day > watched:
            break
        still_open = 1.0
        for t, share, _, _ in curve:
            if t > day:
                break
            still_open = share
        done_by.append([day, round(1 - still_open, 3)])

    # Kept its date: judge only requests whose due date has already passed, closed or not.
    # Judging every closed request instead would flatter long deadlines: with a one-year
    # deadline, the only requests closed so far are the quick ones, and all of them "met" it.
    judged = met = 0
    promised = []
    for r in real:
        if r.due_ms is None or r.state == "transferred":
            continue
        if r.due_ms > r.created_ms:
            promised.append((r.due_ms - r.created_ms) / DAY_MS)
        if r.due_ms <= as_of_ms:
            judged += 1
            met += r.state == "closed" and r.closed_ms <= r.due_ms
    closed = [r for r in real if r.state == "closed"]
    oc = Counter(r.outcome for r in closed)
    still_open = [r for r in real if r.state == "open"]

    rnd = lambda v: None if v is None else round(v, 1)
    out.update(
        median_days=rnd(med), median_lo=rnd(lo), median_hi=rnd(hi), p90_days=rnd(p90), done_by=done_by,
        due_judged=judged, due_met=met,
        promised_days=rnd(statistics.median(promised)) if promised else None,
        closed=len(closed), fixed=oc["fixed"], no_action=oc["no_action"], unspecified=oc["unspecified"],
        transferred=sum(1 for r in real if r.state == "transferred"),
        open=len(still_open),
        open_past_due=sum(1 for r in still_open if r.due_ms is not None and r.due_ms < as_of_ms),
        # How old the backlog is: open for more than a month, and for more than three.
        open_30=sum(1 for r in still_open if as_of_ms - r.created_ms > 30 * DAY_MS),
        open_90=sum(1 for r in still_open if as_of_ms - r.created_ms > 90 * DAY_MS),
    )
    if judged >= MIN_N:
        wlo, whi = wilson(met, judged)
        out.update(on_time=round(met / judged, 3), on_time_lo=round(wlo, 3), on_time_hi=round(whi, 3))
    else:
        out.update(on_time=None, on_time_lo=None, on_time_hi=None)
    return out


# Each measure is a share of an area's residents or households.
MEASURES = {
    "black": ("black", "residents"),
    "hispanic": ("hispanic", "residents"),
    "renters": ("renter_households", "households"),
}
MIN_RESIDENTS = 200   # areas smaller than this (parks, industrial land) are left out of the comparison
MIN_GAP_DAYS = 1.0    # a difference under a day is not called a difference
MIN_GAP_SHARE = 0.2   # nor is one under a fifth of the wait
MIN_AREAS = 30        # a service needs this many usable areas before we split it three ways


def equity(cfg: CityConfig, by_cell: dict, people: dict[str, dict], as_of_ms: int) -> dict | None:
    """Compare thirds of the city, one service at a time.

    Areas are ranked by a measure (say, share of residents who are Black) and cut into
    three equal groups. All requests from each group are pooled and summarized exactly as
    everywhere else. Only the same service is ever compared with itself: mixing services
    would mostly measure what different neighborhoods ask for.
    """
    if not people:
        return None
    out = {"measures": {}, "areas_used": 0}
    for key, (top, bottom) in MEASURES.items():
        shares = {}
        for area, c in people.items():
            if (c.get("residents") or 0) >= MIN_RESIDENTS and c.get(bottom):
                shares[area] = (c.get(top) or 0) / c[bottom]
        ranked = sorted(shares, key=shares.get)
        if len(ranked) < MIN_AREAS:
            continue
        third = len(ranked) // 3
        groups = [ranked[:third], ranked[third:len(ranked) - third], ranked[len(ranked) - third:]]
        out["areas_used"] = len(ranked)
        cuts = [{"areas": len(g), "share_lo": round(shares[g[0]], 3), "share_hi": round(shares[g[-1]], 3),
                 "residents": sum(people[a]["residents"] for a in g)} for g in groups]
        services = {}
        for s in cfg.services:
            pooled = [[r for a in g for r in by_cell.get((s.slug, a), [])] for g in groups]
            stats = [summarize(p, as_of_ms) for p in pooled]
            if any(st["suppressed"] for st in stats):
                continue
            for st, cut in zip(stats, cuts):
                st["per_1000"] = round(1000 * st["n"] / cut["residents"], 1)
            lo, hi = stats[0], stats[2]
            # "Differs" only when the two intervals do not overlap at all.
            differs = None
            if None not in (lo["median_lo"], lo["median_hi"], hi["median_lo"], hi["median_hi"]):
                gap = hi["median_days"] - lo["median_days"]
                # Big samples make tiny gaps "significant". Also require a gap a person would notice.
                matters = abs(gap) >= MIN_GAP_DAYS and abs(gap) >= MIN_GAP_SHARE * max(lo["median_days"], 0.1)
                separate = hi["median_lo"] > lo["median_hi"] or hi["median_hi"] < lo["median_lo"]
                differs = ("slower" if gap > 0 else "faster") if (separate and matters) else "same"
            services[s.slug] = {"groups": stats, "high_vs_low": differs}
        out["measures"][key] = {"cuts": cuts, "services": services}
    return out if out["measures"] else None


def year_on_year(cfg: CityConfig, con: sqlite3.Connection, as_of_ms: int, tz: ZoneInfo) -> dict[str, dict]:
    """Is each service slower or faster than a year ago?

    Compares requests filed in the latest full month with those filed in the same month last year.
    Last year's month has had a year to close and this year's only weeks, which is what Kaplan-Meier
    is for: both medians count the requests still open. A change is called only when the two
    intervals do not overlap and the gap is one a person would notice, the same rule as the equity
    view. Anything else, including a month we did not hold in full, says nothing.
    """
    now = datetime.fromtimestamp(as_of_ms / 1000, tz)
    this_start = (now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)).replace(day=1)
    this_end = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    then_start, then_end = this_start.replace(year=this_start.year - 1), this_end.replace(year=this_end.year - 1)
    ms = lambda d: int(d.timestamp() * 1000)
    oldest = con.execute("SELECT MIN(created_ms) FROM requests WHERE city = ?", (cfg.id,)).fetchone()[0]
    # We must have held last year's month from its start (a quiet first couple of days is allowed).
    if oldest is None or oldest > ms(then_start) + 2 * DAY_MS:
        return {}
    groups = {}
    for key, (a, b) in {"now": (this_start, this_end), "then": (then_start, then_end)}.items():
        reqs, _ = load_requests(cfg, con, as_of_ms, start_ms=ms(a), end_ms=ms(b) - 1)
        by: dict[str, list[Req]] = defaultdict(list)
        for r in reqs:
            by[r.service].append(r)
        groups[key] = by
    out = {}
    for s in cfg.services:
        a, b = summarize(groups["now"].get(s.slug, []), as_of_ms), summarize(groups["then"].get(s.slug, []), as_of_ms)
        if a["suppressed"] or b["suppressed"] or None in (a["median_lo"], a["median_hi"], b["median_lo"], b["median_hi"]):
            continue
        gap = a["median_days"] - b["median_days"]
        matters = abs(gap) >= MIN_GAP_DAYS and abs(gap) >= MIN_GAP_SHARE * max(b["median_days"], 0.1)
        separate = a["median_lo"] > b["median_hi"] or a["median_hi"] < b["median_lo"]
        out[s.slug] = {
            "month": this_start.strftime("%Y-%m"), "now_days": a["median_days"], "then_days": b["median_days"],
            "change": ("slower" if gap > 0 else "faster") if (separate and matters) else "same",
        }
    return out


def by_agency(reqs: list[Req], as_of_ms: int) -> list[dict]:
    """The same figures per responsible department, across every covered service it handles."""
    groups: dict[str, list[Req]] = defaultdict(list)
    for r in reqs:
        if r.agency:
            groups[r.agency].append(r)
    rows = []
    for name, group in groups.items():
        st = summarize(group, as_of_ms)
        if not st["suppressed"]:
            st.pop("done_by", None)
            rows.append({"name": name, "services": len({r.service for r in group}), **st})
    return sorted(rows, key=lambda r: -r["n"]) if len(rows) >= 2 else []


def month_key(ms: int, tz: ZoneInfo) -> str:
    return datetime.fromtimestamp(ms / 1000, tz).strftime("%Y-%m")


def build(cfg: CityConfig, con: sqlite3.Connection, as_of_ms: int | None = None, people: dict | None = None, shapes: dict | None = None) -> dict:
    """Everything the site needs for one city."""
    tz = ZoneInfo(cfg.timezone)
    row = con.execute(
        "SELECT MAX(created_ms), COUNT(*) FROM requests WHERE city = ?", (cfg.id,)
    ).fetchone()
    if not row[1]:
        raise RuntimeError(f"No {cfg.name} requests in the database yet. Run `city311 fetch {cfg.id}` first.")
    newest_ms, rows_total = row
    # A request dated in the future (a typing slip at the city) must not drag the window forward.
    as_of_ms = as_of_ms or min(newest_ms, int(datetime.now(tz).timestamp() * 1000))
    reqs, coverage = load_requests(cfg, con, as_of_ms)

    by_service: dict[str, list[Req]] = defaultdict(list)
    by_cell: dict[tuple[str, str], list[Req]] = defaultdict(list)
    by_month: dict[tuple[str, str], list[Req]] = defaultdict(list)
    no_area = 0
    for r in reqs:
        by_service[r.service].append(r)
        by_month[(r.service, month_key(r.created_ms, tz))].append(r)
        if r.area:
            by_cell[(r.service, r.area)].append(r)
        else:
            no_area += 1

    months = sorted({m for _, m in by_month})
    yoy = year_on_year(cfg, con, as_of_ms, tz)
    services = []
    for s in cfg.services:
        group = by_service.get(s.slug, [])
        trend = []
        for m in months:
            st = summarize(by_month.get((s.slug, m), []), as_of_ms)
            trend.append({"month": m, "n": st["n"], "median_days": st.get("median_days"), "on_time": st.get("on_time")})
        services.append({
            "year_on_year": yoy.get(s.slug),
            "slug": s.slug, "label": s.label, "label_es": s.label_es, "types": list(s.types),
            "what": s.what, "what_es": s.what_es, "funding": s.funding,
            "city": summarize(group, as_of_ms), "trend": trend,
        })

    area_names = sorted({a for _, a in by_cell})
    areas = []
    for name in area_names:
        cells = {s.slug: summarize(by_cell[(s.slug, name)], as_of_ms) for s in cfg.services if (s.slug, name) in by_cell}
        area = {"slug": slugify(name), "name": name, "requests": sum(c["n"] for c in cells.values()), "services": cells}
        if people and name in people:
            area["people"] = people[name]
        areas.append(area)

    last_run = con.execute(
        "SELECT ran_at, mode, rows_read, rows_rejected FROM runs WHERE city = ? ORDER BY ran_at DESC LIMIT 1", (cfg.id,)
    ).fetchone()
    meta = {
        "city": cfg.id, "name": cfg.name, "area_kind": cfg.area_kind, "timezone": cfg.timezone,
        "newest_request": datetime.fromtimestamp(newest_ms / 1000, tz).isoformat(timespec="minutes"),
        "as_of": datetime.fromtimestamp(as_of_ms / 1000, tz).isoformat(timespec="minutes"),
        "window_days": WINDOW_DAYS, "min_n": MIN_N,
        "rows_total": rows_total, **coverage, "rows_without_area": no_area,
        "last_run": dict(last_run) if last_run else None,
        "source": {"name": cfg.source_name, "url": cfg.source_url},
        # Some cities do not publish what happened when a request closed. The site says so.
        "records_outcomes": "outcome" in cfg.fields,
        "has_deadlines": "due" in cfg.fields,
        "state": cfg.state, "stale_after_days": cfg.stale_after_days, "day_precision": cfg.day_precision,
        "report": cfg.report or None, "notes": cfg.notes or None,
    }
    if cfg.people:
        meta["people_source"] = {"name": cfg.people["name"], "url": cfg.people["url"]}
    # The curve is drawn citywide only; dropping it per area keeps the area file small.
    for area in areas:
        for cell in area["services"].values():
            cell.pop("done_by", None)
    eq = equity(cfg, by_cell, people or {}, as_of_ms)
    for measure in (eq or {}).get("measures", {}).values():
        for svc in measure["services"].values():
            for group in svc["groups"]:
                group.pop("done_by", None)
    return {"meta": meta, "services": services, "areas": areas, "equity": eq, "shapes": shapes,
            "agencies": by_agency(reqs, as_of_ms) or None}
