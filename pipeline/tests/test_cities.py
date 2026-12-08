"""Checks that hold for every city file, and for the readers the newer cities use."""
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest

from city311 import fetch, funding, metrics, people, readers, socrata, store
from city311.config import ConfigError, list_cities, load_city, shared_services
from city311.times import start_of_day, to_ms

FIXTURES = Path(__file__).parent / "fixtures"
NY = ZoneInfo("America/New_York")
# Anything that could hold where a person lives or what they wrote. Matched as a pattern so a
# new city's differently-named column is still caught.
PRIVATE = re.compile(r"addr|street|lat|lon|lng|geo|zip|x_?coord|y_?coord|point|location|detail|comment|descr|question|parcel|user", re.I)
# Columns that trip the pattern but hold no location or text: dates and the request's type.
HARMLESS = {"date_created", "date_closed", "date_modified", "date_status_change", "case_close_date", "resolved_date",
            "planned_end_date", "last_updated", "open_date_time", "most_recent_status_date", "sr_type_desc",
            "CreatedDate", "StatusDate", "SERVICECODEDESCRIPTION", "RESOLUTIONDATE",
            "requested_datetime", "updated_datetime", "closed_date", "target_date", "status_description", "created_date",
            "update_date", "overall_service_request_due_date", "OpenedDateTime", "ClosedDateTime", "SLADate",
            "Date_Time_Opened", "Date_Time_Closed", "created_at", "updated_at", "closed_at",
            "created_date_et", "closed_date_et", "last_modified_date_et", "last_modified_date", "resolution_action_updated_date", "descriptor",
            # New York: what the AGENCY says it did, from set phrases. Allowed by name; see CLAUDE.md.
            "resolution_description",
            # New Orleans's name for the council district letter (A to E) of the request, not an address.
            "address_councildis",
            # Austin's council district number (1 to 10) of the request, not an address.
            "sr_location_council_district"}


@pytest.mark.parametrize("city", list_cities())
def test_no_city_file_asks_for_an_address_coordinates_or_free_text(city):
    cfg = load_city(city)
    asked = set(cfg.fields.values()) - set(cfg.computed)
    for expression in cfg.computed.values():
        asked |= set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expression))
    bad = {c for c in asked if PRIVATE.search(c) and c not in HARMLESS}
    assert not bad, f"{city} asks the city for {bad}"


@pytest.mark.parametrize("city", list_cities())
def test_every_city_names_its_state_and_uses_the_shared_services(city):
    cfg = load_city(city)
    # A link is listed only once it has been seen on the city's own page, so it may be absent.
    # A number or link is listed only once it has been seen on the city's own page, so either may be absent;
    # the date of the last look is always recorded.
    assert len(cfg.state) == 2 and cfg.report.get("checked") and cfg.report.get("url", "https://").startswith("https://")
    for s in cfg.services:
        assert s.label and s.label_es, f"{city}: {s.slug} has no label in both languages"
        assert s.slug in shared_services(), f"{city}: {s.slug} is not in pipeline/services.toml"


@pytest.mark.parametrize("city", [c for c in list_cities() if (FIXTURES / f"{c}_page.json").exists() and c != "baltimore"])
def test_real_rows_normalize_and_every_status_is_explained(city):
    cfg = load_city(city)
    page = json.loads((FIXTURES / f"{city}_page.json").read_text())
    if isinstance(page, dict):  # an ArcGIS answer wraps each row
        page = [f["attributes"] for f in page["features"]]
    assert page
    for attrs in page:
        row, why = fetch.normalize(cfg, attrs)
        if row is None:
            assert why == "closed before it was created"
            continue
        assert row["status"] in cfg.status and row["created_ms"] > 0
        assert set(row) == set(store.COLUMNS)


def test_dates_are_read_in_the_citys_own_time_zone():
    assert to_ms(1_796_000_000_000, NY) == 1_796_000_000_000
    assert to_ms("2026-11-01T08:00:00.000", NY) == to_ms("2026-11-01T13:00:00Z", NY)   # EDT ended that morning at 2am
    assert to_ms("2026-07-01 08:00:00", NY) == to_ms("2026-07-01T12:00:00+00:00", NY)
    assert to_ms("2026-07-01T08:00:00", ZoneInfo("America/Chicago")) - to_ms("2026-07-01T08:00:00", NY) == 3_600_000
    assert to_ms("", NY) is None and to_ms("soon", NY) is None and to_ms(None, NY) is None and to_ms(True, NY) is None
    assert start_of_day(to_ms("2026-07-01T23:59:00", NY), NY) == to_ms("2026-07-01T00:00:00", NY)


def test_a_date_only_close_on_the_filing_day_is_kept_as_zero_days():
    cfg = load_city("kansas-city")
    row, why = fetch.normalize(cfg, {"reported_issue": "1", "kind_of_issue": "A Pothole | Pothole in the Street", "open_date_time": "2026-11-01T14:55:00.000",
                                     "resolved_date": "2026-11-01T00:00:00.000", "current_status": "resolved", "council_district": "3"})
    assert why is None and row["closed_ms"] == row["created_ms"] and row["area"] == "District 3"


def test_area_aliases_can_say_a_value_is_not_a_place():
    cfg = load_city("cincinnati")
    base = {"sr_number": "SR1", "date_created": "2026-11-01T00:00:00.000", "sr_status": "NEW"}
    assert fetch.normalize(cfg, {**base, "community_council_neighborhood": "N/A"})[0]["area"] is None
    assert fetch.normalize(cfg, {**base, "community_council_neighborhood": "WEST PRICE HILL"})[0]["area"] == "West Price Hill"
    assert fetch.normalize(cfg, {**base, "community_council_neighborhood": "OTR"})[0]["area"] == "OTR"


def fake_portal(rows):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        q = dict(request.url.params)
        calls.append(q)
        if q["$select"].startswith("count("):
            return httpx.Response(200, json=[{"n": str(len(rows))}])
        start = int(q.get("$offset", 0))
        return httpx.Response(200, json=rows[start:start + int(q["$limit"])])

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


def test_socrata_paging_reads_every_row_once_and_asks_only_for_named_columns():
    client, calls = fake_portal([{"id": str(i)} for i in range(7)])
    got = list(socrata.iter_rows(client, "http://city/resource/x.json", out_fields=["id", "status"], where="a = 'b'", page_size=3))
    assert [r["id"] for r in got] == [str(i) for i in range(7)] and len(calls) == 3
    assert all(c["$select"] == "id,status" and c["$order"] == ":id" and c["$where"] == "a = 'b'" for c in calls)


def test_a_socrata_city_is_read_by_window_then_by_what_changed():
    cfg = load_city("somerville")
    con = store.connect(":memory:")
    rows = [{"id": "1", "type": "Pothole", "date_created": "2026-11-20 09:00:00", "most_recent_status_date": "2026-11-20 09:00:00",
             "most_recent_status": "Open", "ward": "3"}]
    client, calls = fake_portal(rows)
    first = fetch.fetch_city(cfg, con, client=client, log=lambda m: None)
    assert first["mode"] == "full" and "classification = 'Service'" in calls[0]["$where"] and "date_created >= '" in calls[0]["$where"]
    assert not PRIVATE.search(calls[0]["$select"].replace("date_created", "").replace("most_recent_status_date", ""))
    rows[0].update(most_recent_status="Closed", most_recent_status_date="2026-11-22 10:00:00")
    client, calls = fake_portal(rows)
    second = fetch.fetch_city(cfg, con, client=client, log=lambda m: None)
    assert second["mode"] == "incremental" and "most_recent_status_date >= '" in calls[0]["$where"]
    got = con.execute("SELECT status, closed_ms, area FROM requests").fetchall()
    assert len(got) == 1 and got[0]["status"] == "Closed" and got[0]["area"] == "Ward 3" and got[0]["closed_ms"] > 0


def test_a_computed_type_is_selected_and_filtered_as_the_expression():
    cfg = load_city("kansas-city")
    client, calls = fake_portal([])
    list(readers.iter_rows(client, cfg, cfg.layers[0], created_since_ms=1_790_000_000_000))
    assert "issue_type || ' | ' || issue_sub_type as kind_of_issue" in calls[0]["$select"]
    readers.count_rows(client, cfg, cfg.layers[0], type_value="A Pothole | Pothole in the Street", created_from_ms=1_790_000_000_000, created_to_ms=1_795_000_000_000)
    assert "(issue_type || ' | ' || issue_sub_type) = 'A Pothole | Pothole in the Street'" in calls[-1]["$where"]


def test_an_outcome_can_mark_a_closure_as_a_duplicate_or_a_hand_off():
    cfg = load_city("new-orleans")
    con = store.connect(":memory:")
    now = 1_796_000_000_000
    base = {"city": "new-orleans", "type": "Pothole", "area": "District A", "status": "Closed", "created_ms": now - 30 * metrics.DAY_MS,
            "closed_ms": now - 20 * metrics.DAY_MS, "status_ms": now}
    rows = [{**base, "id": f"f{i}", "outcome": "Resolved"} for i in range(30)]
    rows += [{**base, "id": f"d{i}", "outcome": "Duplicate Request"} for i in range(4)]
    rows += [{**base, "id": f"t{i}", "outcome": "Referred to External Agency"} for i in range(3)]
    store.upsert(con, rows)
    st = next(s for s in metrics.build(cfg, con, as_of_ms=now)["services"] if s["slug"] == "pothole")["city"]
    assert st["n"] == 33 and st["duplicates"] == 4 and st["transferred"] == 3 and st["fixed"] == 30 and st["closed"] == 30
    assert st["done_by"][0] == [1, 0.0] and dict(map(tuple, st["done_by"]))[10] > 0.85


def test_a_socrata_city_must_say_how_far_back_to_read(tmp_path):
    text = (Path(metrics.__file__).parent.parent / "cities" / "somerville.toml").read_text()
    (tmp_path / "x.toml").write_text(text.replace("since_days = 500\n", ""))
    with pytest.raises(ConfigError, match="since_days"):
        load_city("x", tmp_path)


def test_funding_keeps_only_live_programs_a_local_government_can_apply_for():
    def item(title, status="open", who=("government_municipal",), cats=("water",)):
        return {"title": title, "status": {"value": status}, "source": "https://agency.example/p", "funders": {"primary": {"name": "Agency"}},
                "acceptedApplicantTypes": [{"value": w} for w in who], "customFields": {"categories": {"value": list(cats)}}}
    got = funding.select([item("A"), item("Closed one", status="closed"), item("For firms", who=("custom",)), item("Roads", cats=("transportation",)),
                          item("Later", status="forecasted"), item("Energy", cats=("energy",))], {"water", "transportation"})
    assert [g["title"] for g in got["water"]] == ["A", "Later"] and [g["title"] for g in got["transportation"]] == ["Roads"]
    assert "energy" not in got


def test_outlines_carry_what_a_browser_needs_to_place_a_point(tmp_path):
    cfg = load_city("dc")
    con = store.connect(":memory:")
    square = {"type": "FeatureCollection", "features": [
        {"properties": {"WARD": "1"}, "geometry": {"type": "Polygon", "coordinates": [[[-77.05, 38.90], [-77.00, 38.90], [-77.00, 38.95], [-77.05, 38.95], [-77.05, 38.90]]]}},
        {"properties": {"WARD": "2"}, "geometry": {"type": "MultiPolygon", "coordinates": [[[[-77.00, 38.90], [-76.95, 38.90], [-76.95, 38.95], [-77.00, 38.95], [-77.00, 38.90]]]]}}]}
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=square)))
    assert people.fetch_boundaries(cfg, con, client) == 2
    shapes = people.shapes_svg(cfg, con)
    assert shapes["names"] == {"ward-1": "Ward 1", "ward-2": "Ward 2"} and set(shapes["paths"]) == {"ward-1", "ward-2"}
    p = shapes["proj"]
    x, y = (-77.025 - p["min_lon"]) * p["kx"], (p["max_lat"] - 38.925) * p["ky"]   # the middle of Ward 1
    assert 0 < x < shapes["width"] / 2 and 0 < y < shapes["height"]


def test_a_note_needs_both_languages_and_a_real_service(tmp_path):
    text = (Path(metrics.__file__).parent.parent / "cities" / "san-antonio.toml").read_text()
    assert load_city("san-antonio").notes["services"]["pothole"]["es"]
    (tmp_path / "x.toml").write_text(text.replace("[notes.services.pothole]", "[notes.services.no-such-service]"))
    with pytest.raises(ConfigError, match="notes.services"):
        load_city("x", tmp_path)


def backlog_city():
    cfg = load_city("somerville")
    con = store.connect(":memory:")
    now = to_ms("2026-12-01T12:00:00", NY)
    day = metrics.DAY_MS
    row = lambda i, created, closed=None: {"city": "somerville", "id": str(i), "type": "Pothole", "area": "Ward 1", "created_ms": created,
                                           "closed_ms": closed, "status": "Closed" if closed else "Open", "status_ms": closed or created}
    rows = [row(i, now - 10 * day) for i in range(10)] + [row(100 + i, now - 45 * day) for i in range(12)] + [row(200 + i, now - 120 * day) for i in range(8)]
    # Last month: fixed in 20 days. The same month a year earlier: fixed in 3.
    rows += [row(1000 + i, to_ms("2026-11-08T09:00:00", NY), to_ms("2026-11-08T09:00:00", NY) + (18 + i % 5) * day) for i in range(40)]
    rows += [row(2000 + i, to_ms("2025-11-10T09:00:00", NY), to_ms("2025-11-10T09:00:00", NY) + (2 + i % 3) * day) for i in range(40)]
    rows += [row(3000, to_ms("2025-11-01T01:00:00", NY), to_ms("2025-11-04T01:00:00", NY))]   # we held that month from its first day
    store.upsert(con, rows)
    return cfg, con, now


def test_the_backlog_is_reported_with_its_age():
    cfg, con, now = backlog_city()
    st = next(s for s in metrics.build(cfg, con, as_of_ms=now)["services"] if s["slug"] == "pothole")["city"]
    assert st["open"] == 30 and st["open_30"] == 20 and st["open_90"] == 8


def test_slower_than_a_year_ago_is_said_only_when_the_gap_is_clear():
    cfg, con, now = backlog_city()
    svc = next(s for s in metrics.build(cfg, con, as_of_ms=now)["services"] if s["slug"] == "pothole")
    assert svc["year_on_year"] == {"month": "2026-11", "now_days": 20.0, "then_days": 3.0, "change": "slower"}, svc["year_on_year"]
    con.execute("DELETE FROM requests WHERE created_ms < ?", (to_ms("2025-11-20T00:00:00", NY),))
    assert next(s for s in metrics.build(cfg, con, as_of_ms=now)["services"] if s["slug"] == "pothole")["year_on_year"] is None


def test_departments_are_summarized_only_when_there_is_more_than_one():
    reqs = [metrics.Req("pothole", "A", 0, None, metrics.DAY_MS * (1 + i % 3), "closed", "fixed", "Streets") for i in range(40)]
    assert metrics.by_agency(reqs, 10 * metrics.DAY_MS) == []
    reqs += [metrics.Req("rats", "A", 0, None, 5 * metrics.DAY_MS, "closed", "fixed", "Health") for _ in range(31)]
    reqs += [metrics.Req("rats", "A", 0, None, 5 * metrics.DAY_MS, "closed", "fixed", "Tiny") for _ in range(3)]
    rows = metrics.by_agency(reqs, 10 * metrics.DAY_MS)
    assert [(r["name"], r["n"], r["services"]) for r in rows] == [("Streets", 40, 1), ("Health", 31, 1)] and "done_by" not in rows[0]


def test_a_very_large_socrata_city_is_first_read_a_week_at_a_time():
    cfg = load_city("chicago")
    client, calls = fake_portal([])
    now = int(__import__("time").time() * 1000)
    # Twenty days back plus a day ahead is three weeks; an hour less keeps a moving clock from adding a sliver of a fourth.
    list(readers.iter_rows(client, cfg, cfg.layers[0], created_since_ms=now - 20 * metrics.DAY_MS + 3_600_000))
    assert len(calls) == 3 and all("created_date >= '" in c["$where"] and "created_date < '" in c["$where"] and "owner_department" in c["$where"] for c in calls)
    client, calls = fake_portal([])
    list(readers.iter_rows(client, cfg, cfg.layers[0], created_since_ms=now - 20 * metrics.DAY_MS, changed_since_ms=now - 3 * metrics.DAY_MS))
    assert len(calls) == 1   # the daily top-up is one small query


def test_a_citys_outcome_phrases_can_live_in_their_own_file_and_are_not_a_city():
    cfg = load_city("nyc")
    assert "nyc-outcomes" not in list_cities()
    assert cfg.outcome["The Department of Transportation inspected this complaint and repaired the problem."] == "fixed"
    assert any(k.startswith("NYC Parks created a work order") and v == "transferred" for k, v in cfg.outcome_state.items())
    assert cfg.max_unmapped_outcome_share == 0.02 and load_city("baltimore").max_unmapped_outcome_share == 0.005


def test_unmapped_outcomes_are_tolerated_up_to_the_citys_own_limit():
    cfg = load_city("nyc")
    now = to_ms("2026-12-01T12:00:00", NY)
    base = {"city": "nyc", "type": "Street Condition | Pothole", "area": "Brooklyn 5", "status": "Closed", "created_ms": now - 30 * metrics.DAY_MS,
            "closed_ms": now - 28 * metrics.DAY_MS, "status_ms": now}
    fixed = "The Department of Transportation inspected this complaint and repaired the problem."
    def city(new_phrases):
        con = store.connect(":memory:")
        store.upsert(con, [{**base, "id": f"f{i}", "outcome": fixed} for i in range(100 - new_phrases)] + [{**base, "id": f"u{i}", "outcome": "A sentence the agency started using yesterday."} for i in range(new_phrases)])
        return con
    st = next(s for s in metrics.build(cfg, city(1), as_of_ms=now)["services"] if s["slug"] == "pothole")["city"]
    assert st["fixed"] == 99 and st["unspecified"] == 1          # 1% unmapped: counted as "no record", run continues
    with pytest.raises(metrics.UnmappedError, match="started using yesterday"):
        metrics.build(cfg, city(5), as_of_ms=now)                # 5% unmapped: stop and ask a person


def test_an_opendatasoft_city_is_read_from_the_export_with_named_columns_only():
    from city311 import opendatasoft
    cfg = load_city("long-beach")
    con = store.connect(":memory:")
    page = json.loads((FIXTURES / "long-beach_page.json").read_text())
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.url.path, dict(request.url.params)))
        if request.url.path.endswith("/records"):
            return httpx.Response(200, json={"total_count": 1, "results": [{"n": len(page)}]})
        return httpx.Response(200, json=page)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    summary = fetch.fetch_city(cfg, con, client=client, log=lambda m: None)
    path, q = calls[0]
    assert path.endswith("/service-requests/exports/json") and summary["rows_read"] == len(page)
    assert set(q["select"].split(",")) == set(cfg.fields.values()) and not PRIVATE.search(q["select"].replace("createddate", "").replace("closeddate", ""))
    assert "createddate >= date'" in q["where"] and q["where"].endswith("Z')")
    assert {r["area"] for r in con.execute("SELECT area FROM requests")} <= {f"District {i}" for i in range(1, 10)}
    assert opendatasoft.count_rows(client, cfg.layers[0], "type = 'Graffiti'") == len(page)
