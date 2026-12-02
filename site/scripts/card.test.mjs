// Tests for the report card's judgments. Run with: node --test scripts/card.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { versusCity, picks, isNoted, noteFor, changeRows, headlines } from "../src/lib/card.ts";

const st = (median, lo, hi, extra = {}) => ({ n: 100, duplicates: 0, suppressed: false, median_days: median, median_lo: lo, median_hi: hi, ...extra });
const row = (slug, area, city, extra = {}) => ({ svc: { slug }, st: area, city, versus: versusCity(area, city), noted: false, ...extra });

test("slower is said only when the intervals are apart and the gap is one a person would notice", () => {
  assert.equal(versusCity(st(10, 8, 12), st(4, 3.5, 4.5)), "slower");
  assert.equal(versusCity(st(2, 1.8, 2.2), st(6, 5.5, 6.5)), "faster");
  assert.equal(versusCity(st(5, 3, 8), st(4, 3.5, 4.5)), "same");          // intervals overlap
  assert.equal(versusCity(st(4.6, 4.55, 4.7), st(4, 3.9, 4.1)), "same");   // apart, but under a day
  assert.equal(versusCity(st(null, null, null), st(4, 3, 5)), null);       // most still open: no median to compare
  assert.equal(versusCity({ n: 5, duplicates: 0, suppressed: true }, st(4, 3, 5)), null);
});

test("the picks are different services, and a cautioned figure is never one of them", () => {
  const city = st(4, 3.5, 4.5);
  const rows = [
    row("pothole", st(30, 25, 35, { on_time: 0.1, open_90: 500 }), city, { noted: true }),   // worst on every count, but cautioned
    row("street-light", st(12, 10, 14, { on_time: 0.3, open_90: 40 }), city),
    row("sidewalk", st(60, 50, 70, { on_time: 0.5, open_90: 200 }), city),
    row("missed-trash", st(20, 18, 22, { on_time: 0.9, open_90: 0 }), city),
  ];
  const got = picks(rows, true);
  assert.deepEqual(got.map((p) => [p.kind, p.row.svc.slug]), [["deadline", "street-light"], ["backlog", "sidewalk"], ["versus", "missed-trash"]]);
});

test("a city with no deadlines leads with its slowest service, and says nothing when nothing stands out", () => {
  const city = st(4, 3.5, 4.5);
  assert.deepEqual(picks([row("a", st(9, 8, 10), city), row("b", st(40, 35, 45), city)], false).map((p) => [p.kind, p.row.svc.slug]), [["slowest", "b"], ["versus", "a"]]);
  assert.deepEqual(picks([row("a", st(2, 1.5, 2.5, { on_time: 0.95 }), st(2, 1.9, 2.1))], true), []);
});

test("what changed: a cautioned service is never a headline, and slower comes first", () => {
  const svc = (slug, n) => ({ slug, city: { n } });
  const c = { meta: { notes: { services: { pothole: { en: "x", es: "x" } } } }, services: [svc("pothole", 900), svc("trash", 500), svc("lights", 300), svc("trees", 100)] };
  assert.equal(isNoted(c, "pothole"), true);
  assert.equal(isNoted(c, "trash"), false);
  const sp = (now, then, change) => ({ now_days: now, then_days: then, now_n: 50, then_n: 50, change });
  const set = {
    speed: { pothole: sp(40, 5, "slower"), lights: sp(2, 6, "faster"), trees: sp(12, 6, "slower") },
    backlog: { trash: { entered: 20, left: 3, open_90: 40 }, pothole: { entered: 90, left: 0, open_90: 300 } },
  };
  const rows = changeRows(c, set);
  assert.deepEqual(rows.map((r) => r.svc.slug), ["pothole", "trash", "lights", "trees"]);   // busiest first in the table
  assert.deepEqual(headlines(rows).map((h) => [h.kind, h.row.svc.slug]), [["slower", "trees"], ["backlog_up", "trash"], ["faster", "lights"]]);
  assert.deepEqual(changeRows(c, undefined), []);
  // One line per service, and no more than two about the backlog.
  const many = { speed: { trees: sp(12, 6, "slower") }, backlog: { trees: { entered: 50, left: 0, open_90: 60 }, trash: { entered: 30, left: 0, open_90: 30 }, lights: { entered: 20, left: 0, open_90: 20 } } };
  assert.deepEqual(headlines(changeRows(c, many)).map((h) => [h.kind, h.row.svc.slug]), [["slower", "trees"], ["backlog_up", "trash"], ["backlog_up", "lights"]]);
});

test("a service mostly handed on carries a caution by rule, and a written caution wins", () => {
  const stat = (n, transferred) => ({ n, transferred, duplicates: 0, suppressed: false });
  const c = { meta: { notes: { services: { street: { en: "Written.", es: "Escrita." } } } },
    services: [{ slug: "dumping", city: stat(100, 59) }, { slug: "pothole", city: stat(100, 50) }, { slug: "street", city: stat(100, 66) }] };
  assert.match(noteFor(c, "dumping", "en"), /^6 in 10 of these requests were handed/);
  assert.match(noteFor(c, "dumping", "es"), /^6 de cada 10/);
  assert.equal(noteFor(c, "pothole", "en"), null);                         // half is not more than half
  assert.equal(noteFor(c, "street", "en"), "Written.");                    // never both
  assert.match(noteFor(c, "pothole", "en", stat(40, 30)), /^8 in 10/);    // one area where most are handed on
  assert.equal(isNoted(c, "dumping"), true);
  assert.equal(isNoted(c, "pothole"), false);
  assert.equal(noteFor(c, "pothole", "en", { n: 10, transferred: 9, duplicates: 0, suppressed: true }), null); // too few to say anything
});
