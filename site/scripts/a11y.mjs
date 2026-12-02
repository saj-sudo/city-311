// Runs axe on every kind of page at three widths in both themes, and fails on any
// violation or any page that scrolls sideways. Expects the built site on localhost:4321.
import { chromium } from "playwright";
import { createRequire } from "node:module";
import fs from "node:fs";

const axeSource = fs.readFileSync(createRequire(import.meta.url).resolve("axe-core/axe.min.js"), "utf8");
const BASE = process.env.BASE_URL ?? "http://localhost:4321";
// A sample of every kind of page for every city, read from the data the site was built from,
// so a new city is checked without anyone remembering to list it here.
const DATA = new URL("../data/", import.meta.url);
const PAGES = ["/", "/method/", "/es/", "/es/method/", "/404.html"];
for (const id of fs.readdirSync(DATA).sort()) {
  if (!fs.existsSync(new URL(`${id}/meta.json`, DATA))) continue;
  const load = (f) => JSON.parse(fs.readFileSync(new URL(`${id}/${f}`, DATA), "utf8"));
  const areas = load("areas.json").sort((a, b) => b.requests - a.requests), services = load("services.json").filter((s) => !s.city.suppressed);
  PAGES.push(`/${id}/`, `/${id}/${areas[0].slug}/`, `/${id}/${areas[0].slug}/card/`, `/${id}/service/${services[0].slug}/`, `/es/${id}/${areas[0].slug}/`, `/${id}/changes/`, `/${id}/${areas[0].slug}/changes/`, `/es/${id}/changes/`);
  if (fs.existsSync(new URL(`${id}/equity.json`, DATA))) PAGES.push(`/${id}/equity/`);
}
const WIDTHS = [360, 768, 1280];

const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH, args: ["--no-sandbox"] } : {});
let problems = 0, checks = 0;
for (const colorScheme of ["light", "dark"]) {
  for (const width of WIDTHS) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme });
    const page = await ctx.newPage();
    // Nothing may be requested from another site just by opening a page. (The address lookup
    // does so only when a visitor submits it, which this script never does.)
    page.on("request", (req) => { if (!req.url().startsWith(BASE) && !req.url().startsWith("data:")) { console.log(`FAIL ${page.url()}: requested ${req.url()}`); problems++; } });
    for (const p of PAGES) {
      const res = await page.goto(BASE + p, { waitUntil: "networkidle" });
      checks++;
      if (!res || res.status() !== 200) { console.log(`FAIL ${p}: HTTP ${res?.status()}`); problems++; continue; }
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (sideways > 0) { console.log(`FAIL ${p} at ${width}px: scrolls sideways by ${sideways}px`); problems++; }
      await page.evaluate(axeSource);
      const result = await page.evaluate(() => window.axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"] }));
      for (const v of result.violations) {
        problems++;
        console.log(`FAIL ${p} at ${width}px ${colorScheme}: ${v.id} (${v.nodes.length}) ${v.help}\n     ${v.nodes[0].html.slice(0, 160)}`);
      }
    }
    await ctx.close();
  }
}
await browser.close();
console.log(`${checks} page checks, ${problems} problem(s).`);
process.exit(problems ? 1 : 0);
