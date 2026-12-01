"""The monthly "what changed" figures: speed against a year earlier, and the old backlog."""
import json
from zoneinfo import ZoneInfo

from city311 import export, metrics, store
from city311.config import load_city
from city311.times import to_ms

NY = ZoneInfo("America/New_York")
DAY = metrics.DAY_MS
NOV = to_ms("2026-11-01T00:00:00", NY)
DEC = to_ms("2026-12-01T00:00:00", NY)


def req(created, state="open", closed=None):
    return metrics.Req("pothole", "Ward 1", created, None, closed, state, "fixed")


def test_backlog_moves_count_crossing_leaving_and_what_remains():
    reqs = [
        req(NOV - 85 * DAY),                                   # turns 90 days old in November, still open: entered
        req(NOV - 80 * DAY, "closed", NOV + 2 * DAY),          # closed before it turned 90: never in the backlog
        req(NOV - 55 * DAY),                                   # turns 90 in December: not yet
        req(NOV - 120 * DAY, "closed", NOV + 5 * DAY),         # old, closed in November: left
        req(NOV - 120 * DAY, "transferred", NOV + 6 * DAY),    # old, handed on in November: left too
        req(NOV - 120 * DAY, "closed", DEC + 1 * DAY),         # old, closed after the month: still there at its end
        req(NOV - 200 * DAY),                                  # old and still open
        req(NOV - 120 * DAY, "duplicate", NOV + 1 * DAY),      # duplicates are not requests of their own
    ]
    assert metrics.backlog_moves(reqs, NOV, DEC) == {"entered": 1, "left": 2, "open_90": 3}


def city_with_history():
    cfg = load_city("somerville")
    con = store.connect(":memory:")
    now = to_ms("2026-12-01T12:00:00", NY)
    rows = []
    row = lambda i, area, created, closed=None: rows.append({
        "city": "somerville", "id": str(i), "type": "Pothole", "area": area, "created_ms": created,
        "closed_ms": closed, "status": "Closed" if closed else "Open", "status_ms": closed or created})
    # Ward 1: Sep to Nov this year fixed in about 20 days, a year earlier in about 3. Ward 2: the same both years.
    for i in range(60):
        for area, now_days, then_days in (("Ward 1", 18, 2), ("Ward 2", 3, 3)):
            t = to_ms("2026-09-05T09:00:00", NY) + i * DAY
            row(f"{area}-n{i}", area, t, t + (now_days + i % 5) * DAY)
            t = to_ms("2025-09-05T09:00:00", NY) + i * DAY
            row(f"{area}-t{i}", area, t, t + (then_days + i % 3) * DAY)
    row("first", "Ward 2", to_ms("2025-09-01T01:00:00", NY), to_ms("2025-09-02T01:00:00", NY))  # held from the start
    # Ward 1's old backlog: eight open requests turn 90 days old in November.
    for i in range(8):
        row(f"old{i}", "Ward 1", NOV - (85 - i) * DAY)
    store.upsert(con, rows)
    return cfg, con, now


def test_changes_name_only_clear_differences():
    cfg, con, now = city_with_history()
    ch = metrics.build(cfg, con, as_of_ms=now)["changes"]
    assert ch["month"] == "2026-11" and ch["window"] == ["2026-09", "2026-11"]
    w1 = ch["areas"]["ward-1"]
    assert w1["speed"]["pothole"]["change"] == "slower" and w1["speed"]["pothole"]["then_days"] < 5
    assert w1["backlog"]["pothole"]["entered"] == 8
    assert "ward-2" not in ch["areas"]  # the same both years: nothing to say, so nothing is listed
    assert ch["city"]["speed"]["pothole"]["change"] == "slower"


def test_changes_say_nothing_without_last_years_months():
    cfg, con, now = city_with_history()
    con.execute("DELETE FROM requests WHERE created_ms < ?", (to_ms("2025-10-01T00:00:00", NY),))
    ch = metrics.build(cfg, con, as_of_ms=now)["changes"]
    assert "window" not in ch and not ch["city"]["speed"]


def test_the_published_history_keeps_twelve_months_and_replaces_a_rerun(tmp_path):
    path = tmp_path / "changes.json"
    for m in range(1, 13):
        export.write_changes({"month": f"2026-{m:02d}", "city": {}, "areas": {}}, path)
    export.write_changes({"month": "2026-12", "city": {"x": 1}, "areas": {}}, path)
    export.write_changes({"month": "2026-12", "city": {"x": 2}, "areas": {}}, path)
    months = json.loads(path.read_text())["months"]
    assert [m["month"] for m in months][:2] == ["2026-12", "2026-11"] and len(months) == 12
    assert months[0]["city"] == {"x": 2} and months[-1]["month"] == "2026-01"


def test_services_mostly_handed_on_are_named():
    st = lambda n, t: {"n": n, "transferred": t, "suppressed": False}
    result = {"services": [{"slug": "a", "city": st(100, 51)}, {"slug": "b", "city": st(100, 50)},
                           {"slug": "c", "city": {"n": 10, "suppressed": True}}]}
    assert metrics.handed_on(result) == [("a", 0.51)]
