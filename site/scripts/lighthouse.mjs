// Lighthouse on one page of each kind, with its default throttled-phone profile. Fails when a
// score drops below the floor. Expects the built site on localhost:4321 (npx astro preview).
// Chrome comes from CHROME_PATH, else Playwright's own Chromium.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { chromium } from "playwright";

const VERSION = "13.7.0";
const BASE = process.env.BASE_URL ?? "http://localhost:4321";
// Under what was measured on 2026-12-07 (performance 91 to 100), so a real slip fails and run-to-run noise does not.
// SEO sits at 90 without SITE_URL (canonical links need a full address).
const FLOOR = { performance: 85, accessibility: 100, "best-practices": 100, seo: 90 };

const DATA = new URL("../data/", import.meta.url);
const load = (f) => JSON.parse(fs.readFileSync(new URL(`baltimore/${f}`, DATA), "utf8"));
const area = load("areas.json").sort((a, b) => b.requests - a.requests)[0].slug;
const service = load("services.json").find((s) => !s.city.suppressed).slug;
const PAGES = ["/", "/baltimore/", `/baltimore/${area}/`, `/baltimore/${area}/card/`, `/baltimore/service/${service}/`, "/es/baltimore/"];

const chrome = process.env.CHROME_PATH ?? process.env.CHROMIUM_PATH ?? chromium.executablePath();
const out = fs.mkdtempSync("/tmp/lh-");
let problems = 0;
const rows = [];
for (const path of PAGES) {
  const file = `${out}/${path.replaceAll("/", "_") || "home"}.json`;
  execFileSync("npx", ["-y", `lighthouse@${VERSION}`, BASE + path, "--quiet", "--output=json", `--output-path=${file}`,
    "--chrome-flags=--headless=new --no-sandbox"], { env: { ...process.env, CHROME_PATH: chrome }, stdio: ["ignore", "ignore", "inherit"] });
  const report = JSON.parse(fs.readFileSync(file, "utf8"));
  const scores = Object.fromEntries(Object.entries(report.categories).map(([k, v]) => [k, Math.round(v.score * 100)]));
  const kb = Math.round(report.audits["total-byte-weight"].numericValue / 1024);
  const low = Object.entries(FLOOR).filter(([k, floor]) => scores[k] < floor);
  problems += low.length;
  rows.push(`${low.length ? "FAIL" : "ok  "} ${path}  ${Object.entries(scores).map(([k, v]) => `${k} ${v}`).join(", ")}, ${kb} KB`);
  console.log(rows.at(-1));
  for (const [k] of low) {
    const failing = report.categories[k].auditRefs.map((r) => report.audits[r.id]).filter((a) => a.score !== null && a.score < 1 && a.scoreDisplayMode !== "informative");
    for (const a of failing.slice(0, 5)) console.log(`       ${k}: ${a.title}`);
  }
}
console.log(`${problems} score(s) below the floor.`);
process.exit(problems ? 1 : 0);
