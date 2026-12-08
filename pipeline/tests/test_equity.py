import json

import pytest

from city311 import metrics, people, store
from city311.config import load_city

DAY = metrics.DAY_MS
NOW = 1_796_000_000_000


@pytest.fixture
def cfg():
    return load_city("baltimore")


def cell(area_i, days, n=40):
    created = NOW - 60 * DAY
    return [metrics.Req("pothole", f"A{area_i}", created, created + 5 * DAY, created + days * DAY, "closed", "fixed") for _ in range(n)]


def make(days_for, n_areas=30, small=()):
    """30 areas ranked by share of Black residents; days_for(i) sets each area's fix time."""
    ppl, cells = {}, {}
    for i in range(n_areas):
        ppl[f"A{i}"] = {"residents": 50 if i in small else 1000, "black": i * 30, "hispanic": 10, "white": 5,
                        "households": 400, "renter_households": 200}
        cells[("pothole", f"A{i}")] = cell(i, days_for(i))
    return ppl, cells


def test_thirds_are_equal_and_ordered(cfg):
    ppl, cells = make(lambda i: 3)
    eq = metrics.equity(cfg, cells, ppl, NOW)
    cuts = eq["measures"]["black"]["cuts"]
    assert [c["areas"] for c in cuts] == [10, 10, 10]
    assert cuts[0]["share_hi"] <= cuts[1]["share_lo"] <= cuts[1]["share_hi"] <= cuts[2]["share_lo"]
    svc = eq["measures"]["black"]["services"]["pothole"]
    assert svc["high_vs_low"] == "same" and [g["n"] for g in svc["groups"]] == [400, 400, 400]
    assert svc["groups"][0]["per_1000"] == 40.0  # 400 reports over 10,000 residents


def test_a_clear_gap_is_named_and_a_small_one_is_not(cfg):
    slow_top = metrics.equity(cfg, make(lambda i: 9 if i >= 20 else 3)[1], make(lambda i: 3)[0], NOW)
    assert slow_top["measures"]["black"]["services"]["pothole"]["high_vs_low"] == "slower"
    quick_top = metrics.equity(cfg, make(lambda i: 3 if i >= 20 else 9)[1], make(lambda i: 3)[0], NOW)
    assert quick_top["measures"]["black"]["services"]["pothole"]["high_vs_low"] == "faster"
    # Half a day apart on a 3-day wait: statistically separate, but not a difference a person would notice.
    tiny = metrics.equity(cfg, make(lambda i: 3.5 if i >= 20 else 3)[1], make(lambda i: 3)[0], NOW)
    assert tiny["measures"]["black"]["services"]["pothole"]["high_vs_low"] == "same"
    # A whole day apart, but under a fifth of a long wait.
    long_wait = metrics.equity(cfg, make(lambda i: 21 if i >= 20 else 20)[1], make(lambda i: 3)[0], NOW)
    assert long_wait["measures"]["black"]["services"]["pothole"]["high_vs_low"] == "same"


def test_tiny_areas_are_left_out_and_too_few_areas_means_no_view(cfg):
    ppl, cells = make(lambda i: 3, n_areas=33, small={0, 1, 2})
    assert metrics.equity(cfg, cells, ppl, NOW)["areas_used"] == 30
    ppl, cells = make(lambda i: 3, n_areas=29)
    assert metrics.equity(cfg, cells, ppl, NOW) is None
    assert metrics.equity(cfg, cells, {}, NOW) is None


def test_a_service_too_thin_in_any_third_is_not_compared(cfg):
    ppl, cells = make(lambda i: 3)
    for i in range(20, 30):
        cells[("pothole", f"A{i}")] = cell(i, 3, n=2)  # 20 requests in the top third: under the minimum
    assert "pothole" not in metrics.equity(cfg, cells, ppl, NOW)["measures"]["black"]["services"]


def test_mostly_open_groups_give_no_verdict(cfg):
    ppl, cells = make(lambda i: 3)
    created = NOW - 60 * DAY
    for i in range(20, 30):
        cells[("pothole", f"A{i}")] = [metrics.Req("pothole", f"A{i}", created, created + 5 * DAY, None, "open", "unspecified")] * 40
    assert metrics.equity(cfg, cells, ppl, NOW)["measures"]["black"]["services"]["pothole"]["high_vs_low"] is None


def test_outlines_become_one_shared_frame(cfg):
    con = store.connect(":memory:")
    con.executescript(people.SCHEMA)
    square = lambda x, y: [[[x, y], [x + 0.01, y], [x + 0.01, y + 0.01], [x, y + 0.01], [x, y]]]
    con.execute("INSERT INTO area_shapes VALUES ('baltimore', 'West End', ?)", (json.dumps(square(-76.70, 39.30)),))
    con.execute("INSERT INTO area_shapes VALUES ('baltimore', 'East End', ?)", (json.dumps(square(-76.60, 39.30)),))
    con.execute("INSERT INTO area_shapes VALUES ('baltimore', 'Nowhere', '[]')")
    out = people.shapes_svg(cfg, con, width=600)
    assert set(out["paths"]) == {"west-end", "east-end"} and out["width"] == 600 and out["height"] > 0
    assert out["paths"]["west-end"].startswith("M0.0 ") and out["paths"]["east-end"].endswith("Z")
    assert people.shapes_svg(load_city("dc"), con) is None


def test_resident_counts_are_read_by_the_citys_column_names(cfg, monkeypatch):
    con = store.connect(":memory:")
    body = {"features": [{"attributes": {"Name": " Upton ", "Population": 9000, "Blk_AfAm": 8000, "Hisp_Lat": 100, "White": 300,
                                          "Occ_Occupi": 3000, "Tenure_Ren": 2400}, "geometry": {"rings": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}}]}
    monkeypatch.setattr(people.arcgis, "_get", lambda client, url, params: body)
    assert people.fetch_people(cfg, con, client=object()) == 1
    assert people.load_people(cfg, con) == {"Upton": {"residents": 9000, "black": 8000, "hispanic": 100, "white": 300,
                                                       "households": 3000, "renter_households": 2400}}


def test_outlines_are_read_weekly_and_kept_when_a_read_fails(cfg):
    from city311.net import SourceError
    con = store.connect(":memory:")
    calls = []
    def ok(cfg, con):
        calls.append(1)
        return 5
    def down(cfg, con):
        calls.append(1)
        raise SourceError("busy")
    day = 86_400_000
    assert people.refresh(cfg, con, "boundaries", ok, now_ms=10 * day) == "boundaries: 5 areas read"
    assert "kept from" in people.refresh(cfg, con, "boundaries", down, now_ms=12 * day) and len(calls) == 1
    assert "could not be read" in people.refresh(cfg, con, "boundaries", down, now_ms=18 * day) and len(calls) == 2
    with pytest.raises(SourceError):
        people.refresh(cfg, con, "people", down, now_ms=18 * day)


def test_somerville_wards_are_read_from_the_citys_zipped_shapefile():
    """A recorded copy of the city's 2017 ward file, in Massachusetts state-plane feet."""
    from pathlib import Path
    import httpx
    blob = (Path(__file__).parent / "fixtures" / "somerville_wards.zip").read_bytes()
    cfg = load_city("somerville")
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=blob)))
    con = store.connect(":memory:")
    assert people.fetch_boundaries(cfg, con, client) == 7
    shapes = people.shapes_svg(cfg, con)
    assert sorted(shapes["names"].values()) == [f"Ward {i}" for i in range(1, 8)]
    # The city's own extent, about -71.135 to -71.073 and 42.373 to 42.418.
    p = shapes["proj"]
    assert -71.136 < p["min_lon"] < -71.133 and 42.417 < p["max_lat"] < 42.42
