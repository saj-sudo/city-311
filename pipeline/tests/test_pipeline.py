import csv
import json
from pathlib import Path

import httpx
import pytest

from city311 import arcgis, export, fetch, metrics, net, store
from city311.config import ConfigError, list_cities, load_city

FIXTURES = Path(__file__).parent / "fixtures"
DAY = metrics.DAY_MS
NOW = 1_796_000_000_000  # a fixed "as of" so tests never depend on today's date


@pytest.fixture
def cfg():
    return load_city("baltimore")


def test_every_city_file_loads_and_maps_each_type_once():
    assert "baltimore" in list_cities()
    for city in list_cities():
        c = load_city(city)
        assert c.services and c.layers
        assert set(c.status.values()) <= {"open", "closed", "duplicate", "transferred"}


def test_a_bad_city_file_is_refused_in_plain_words(tmp_path):
    text = (Path(metrics.__file__).parent.parent / "cities" / "baltimore.toml").read_text()
    (tmp_path / "x.toml").write_text(text.replace('"New" = "open"', '"New" = "sort of open"'))
    with pytest.raises(ConfigError, match="must be one of"):
        load_city("x", tmp_path)
    with pytest.raises(ConfigError, match="No city file"):
        load_city("atlantis", tmp_path)


def test_never_asks_the_city_for_addresses_or_free_text(cfg):
    asked = {v.lower() for v in cfg.fields.values()}
    assert not asked & {"address", "streetaddress", "details", "latitude", "longitude", "geolocation", "zipcode"}


def test_normalize_real_rows(cfg):
    page = json.loads((FIXTURES / "baltimore_page.json").read_text())
    rows = [fetch.normalize(cfg, f["attributes"]) for f in page["features"]]
    assert all(why is None for _, why in rows)
    for row, _ in rows:
        assert row["city"] == "baltimore" and row["created_ms"] > 0
        assert row["status"] in cfg.status  # every status in real data is explained
        assert row["agency"] == (row["agency"] or "").strip()  # the city pads this field with spaces
        assert "address" not in row


def test_normalize_cleans_text_and_rejects_unusable_rows(cfg):
    base = {"ServiceRequestNum": "26-1", "CreatedDate": 1000, "CloseDate": 2000, "SRStatus": " Closed ",
            "Outcome": "Work could not be\xa0completed", "Neighborhood": "  Upton ", "SRType": "TRM-Potholes"}
    row, why = fetch.normalize(cfg, base)
    assert why is None and row["outcome"] == "Work could not be completed" and row["area"] == "Upton" and row["status"] == "Closed"
    assert fetch.normalize(cfg, {**base, "ServiceRequestNum": " "})[1] == "no request number"
    assert fetch.normalize(cfg, {**base, "CreatedDate": None})[1] == "no created date"
    assert fetch.normalize(cfg, {**base, "CloseDate": 500})[1] == "closed before it was created"


def fake_layer(rows, page_size):
    """A stand-in ArcGIS server that pages by object id the way the real one does."""
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        q = dict(request.url.params)
        if "where" not in q:
            return httpx.Response(200, json={"objectIdField": "RowID"})
        calls.append(q)
        if "returnCountOnly" in q:
            return httpx.Response(200, json={"count": len(rows)})
        after = int(q["where"].rsplit(">", 1)[1])
        page = [r for r in rows if r["RowID"] > after][:page_size]
        return httpx.Response(200, json={"features": [{"attributes": r} for r in page]})

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


def test_paging_reads_every_row_once():
    rows = [{"RowID": i, "x": i} for i in range(1, 8)]
    client, calls = fake_layer(rows, 3)
    got = list(arcgis.iter_rows(client, "http://city/layer", oid_field="RowID", out_fields=["x"], page_size=3))
    assert [r["RowID"] for r in got] == list(range(1, 8))
    assert len(calls) == 3
    assert all(c["returnGeometry"] == "false" for c in calls)


def test_object_id_column_is_read_from_the_layer_not_assumed():
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"fields": [{"name": "ESRI_OID", "type": "esriFieldTypeOID"}]})))
    assert arcgis.oid_field(client, "http://city/layer") == "ESRI_OID"


def test_server_error_inside_a_200_is_reported(monkeypatch):
    monkeypatch.setattr(net.time, "sleep", lambda s: None)
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"error": {"code": 400}})))
    with pytest.raises(arcgis.SourceError, match="Could not read"):
        list(arcgis.iter_rows(client, "http://city/layer", oid_field="RowID", out_fields=[]))


def test_fetch_twice_does_not_duplicate_and_picks_up_a_closure(cfg):
    con = store.connect(":memory:")
    src = [{"RowID": 1, "ServiceRequestNum": "26-1", "SRType": "TRM-Potholes", "CreatedDate": NOW - 5 * DAY,
            "StatusDate": NOW - 5 * DAY, "SRStatus": "Open", "Neighborhood": "Upton"},
           {"RowID": 2, "ServiceRequestNum": "", "CreatedDate": NOW}]
    client, _ = fake_layer(src, 2000)
    first = fetch.fetch_city(cfg, con, client=client, log=lambda m: None)
    assert first["mode"] == "full" and first["rejected"] == {"no request number": 2}  # once per layer
    src[0].update(SRStatus="Closed", CloseDate=NOW - DAY, StatusDate=NOW - DAY)
    client, calls = fake_layer(src, 2000)
    second = fetch.fetch_city(cfg, con, client=client, log=lambda m: None)
    assert second["mode"] == "incremental" and "TIMESTAMP" in calls[0]["where"]
    rows = con.execute("SELECT status, closed_ms FROM requests").fetchall()
    assert len(rows) == 1 and rows[0]["status"] == "Closed" and rows[0]["closed_ms"] == NOW - DAY


def seed(con, rows):
    store.upsert(con, [{"city": "baltimore", "type": "TRM-Potholes", "area": "Upton", **r} for r in rows])


def req(i, days_open=None, *, status="Closed", due=5, outcome="Work completed", age=60, **extra):
    created = NOW - age * DAY
    return {"id": f"r{i}", "created_ms": created, "due_ms": None if due is None else created + due * DAY,
            "closed_ms": None if days_open is None else created + days_open * DAY,
            "status": status, "status_ms": created, "outcome": outcome, **extra}


def test_metrics_for_one_neighborhood(cfg):
    con = store.connect(":memory:")
    rows = [req(i, 2) for i in range(20)]                      # 20 fixed in 2 days, on time
    rows += [req(100 + i, 9) for i in range(10)]               # 10 fixed in 9 days, late
    rows += [req(200 + i, 1, outcome="SR assessed and no cause for action determined") for i in range(5)]
    rows += [req(300 + i, 1, outcome="Your issue has been reviewed and is considered closed") for i in range(3)]
    rows += [req(400 + i, None, status="Open") for i in range(4)]              # open 60 days, past due
    rows += [req(500 + i, 1, status="Closed (Duplicate)") for i in range(6)]   # set aside
    rows += [req(600 + i, 3, status="Closed (Transferred)") for i in range(2)]
    rows += [req(700, None, status="New", age=1)]                              # not due yet: not judged
    seed(con, rows)
    result = metrics.build(cfg, con, as_of_ms=NOW)
    st = next(s for s in result["services"] if s["slug"] == "pothole")["city"]

    assert st["n"] == 45 and st["duplicates"] == 6 and not st["suppressed"]
    assert st["closed"] == 38 and st["fixed"] == 30 and st["no_action"] == 5 and st["unspecified"] == 3
    assert st["transferred"] == 2 and st["open"] == 5 and st["open_past_due"] == 4
    assert st["median_days"] == 2.0 and st["promised_days"] == 5.0
    # Judged: 38 closed + 4 open past due = 42. Met: 20 + 5 + 3 = 28.
    assert st["due_judged"] == 42 and st["due_met"] == 28 and st["on_time"] == round(28 / 42, 3)
    assert st["on_time_lo"] < st["on_time"] < st["on_time_hi"]
    # Nine in ten had not closed by 9 days: the open ones hold the slow end open.
    assert st["p90_days"] is None

    area = next(a for a in result["areas"] if a["name"] == "Upton")
    assert area["slug"] == "upton" and area["services"]["pothole"]["n"] == 45
    assert result["meta"]["rows_covered"] == len(rows)


def test_a_deadline_longer_than_we_have_watched_is_not_scored_as_always_met(cfg):
    con = store.connect(":memory:")
    # 40 requests filed 60 days ago with a 300-day deadline. 35 closed fast, 5 still open.
    seed(con, [req(i, 3, due=300) for i in range(35)] + [req(100 + i, None, status="Open", due=300) for i in range(5)])
    st = metrics.build(cfg, con, as_of_ms=NOW)["services"][0]["city"]
    assert st["due_judged"] == 0 and st["on_time"] is None and st["promised_days"] == 300.0


def test_small_groups_are_withheld_not_guessed(cfg):
    con = store.connect(":memory:")
    seed(con, [req(i, 2) for i in range(29)])
    st = metrics.build(cfg, con, as_of_ms=NOW)["services"][0]["city"]
    assert st == {"n": 29, "duplicates": 0, "suppressed": True}


def test_an_unexplained_status_stops_the_run(cfg):
    con = store.connect(":memory:")
    seed(con, [req(1, 2, status="Closed (Mystery)")])
    with pytest.raises(metrics.UnmappedError, match="Closed \\(Mystery\\)"):
        metrics.build(cfg, con, as_of_ms=NOW)


def test_information_calls_and_old_requests_are_left_out(cfg):
    con = store.connect(":memory:")
    seed(con, [req(i, 2) for i in range(30)] + [req(900, 2, type="ECC-Information Request"), req(901, 2, age=400)])
    result = metrics.build(cfg, con, as_of_ms=NOW)
    assert result["meta"]["rows_in_window"] == 31 and result["meta"]["rows_covered"] == 30


def test_export_publishes_aggregates_only(cfg, tmp_path):
    con = store.connect(":memory:")
    seed(con, [req(i, 2) for i in range(40)] + [req(1000 + i, 2, area="Tiny Place") for i in range(3)])
    paths = export.write_city(metrics.build(cfg, con, as_of_ms=NOW), tmp_path / "data", tmp_path / "public")
    assert {p.name for p in paths} == {"meta.json", "services.json", "areas.json", "changes.json", "baltimore-fix-times.csv"}
    rows = list(csv.DictReader((tmp_path / "public" / "baltimore-fix-times.csv").open()))
    assert [r["area"] for r in rows] == ["(citywide)", "Upton"]  # the 3-request neighborhood is withheld
    blob = "".join(p.read_text() for p in paths)
    assert "r1" not in json.loads((tmp_path / "data/baltimore/areas.json").read_text())[0] and "ServiceRequestNum" not in blob


def _req(i, created):
    return {"city": "x", "id": i, "type": "Pothole", "created_ms": created}


def test_prune_unseen_drops_requests_the_city_removed():
    con = store.connect(":memory:")
    store.upsert(con, [_req(str(i), 1000 + i) for i in range(10)] + [_req("old", 1)])
    # The city still returns 0..8; request 9 was removed. The old row is outside the window.
    dropped = store.prune_unseen(con, "x", 1000, {str(i) for i in range(9)})
    assert dropped == 1
    ids = {r[0] for r in con.execute("SELECT id FROM requests")}
    assert "9" not in ids and "old" in ids


def test_prune_unseen_refuses_when_the_reread_came_back_mostly_empty():
    con = store.connect(":memory:")
    store.upsert(con, [_req(str(i), 1000 + i) for i in range(10)])
    assert store.prune_unseen(con, "x", 1000, {"0", "1"}) == 0
    assert con.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 10


def _flaky(answers):
    """A server that gives each answer in turn, then keeps giving the last."""
    seen = []
    def handler(request):
        seen.append(request)
        status, headers = answers[min(len(seen) - 1, len(answers) - 1)]
        return httpx.Response(status, json=[{"n": "1"}] if status == 200 else {"message": "busy"}, headers=headers)
    return httpx.Client(transport=httpx.MockTransport(handler)), seen


def test_a_busy_server_is_asked_again_with_growing_waits():
    from city311 import socrata
    client, seen = _flaky([(503, {}), (429, {"Retry-After": "30"}), (503, {}), (200, {})])
    waits = []
    assert net.call(client, "http://city/x", {}, lambda r: r.json(), sleep=waits.append) == [{"n": "1"}]
    assert len(seen) == 4
    assert waits[1] >= 30  # Retry-After is honoured
    assert 2 <= waits[0] < 3 and 8 <= waits[2] < 9
    client, _ = _flaky([(503, {}), (200, {})])
    import city311.net as n
    old = n.time.sleep
    n.time.sleep = lambda s: None
    try:
        assert socrata.count_rows(client, "http://city/x") == 1
    finally:
        n.time.sleep = old


def test_a_refusal_or_a_bad_query_is_not_retried():
    for status in (400, 403):
        client, seen = _flaky([(status, {})])
        with pytest.raises(net.SourceError):
            net.call(client, "http://city/x", {}, net.json_ok("http://city/x"), sleep=lambda s: None)
        assert len(seen) == 1


def test_a_server_that_stays_down_is_given_up_on():
    client, seen = _flaky([(503, {})])
    with pytest.raises(net.SourceError, match="after 7 tries"):
        net.call(client, "http://city/x", {}, net.json_ok("http://city/x"), sleep=lambda s: None)
    assert len(seen) == net.TRIES


def test_an_interrupted_first_read_resumes_one_slice_before_the_newest_request_held():
    from datetime import datetime, timezone
    from urllib.parse import parse_qs, urlparse
    cfg = load_city("nyc")
    con = store.connect(":memory:")
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    store.upsert(con, [{"city": "nyc", "id": "1", "type": "x", "created_ms": now - 100 * DAY, "due_ms": None, "closed_ms": None,
                        "status": "Open", "status_ms": None, "outcome": None, "area": None, "agency": None}])
    wheres = []
    def handler(request):
        wheres.append(parse_qs(urlparse(str(request.url)).query)["$where"][0])
        return httpx.Response(200, json=[])
    client = httpx.Client(transport=httpx.MockTransport(handler))
    out = fetch.fetch_city(cfg, con, client=client, log=lambda m: None)
    assert "resumed" in out["mode"]
    assert 15 <= len(wheres) <= 17  # about 107 days in weekly slices, not 500
