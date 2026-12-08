// Prints the report card of every city's busiest area to PDF, as a visitor's browser would, and
// fails if one runs past a single US Letter page, scrolls sideways when printed, or still shows
// the site's navigation. Expects the built site on localhost:4321. With SHOTS=<folder>, also
// saves a picture of each printed card for a person to look at.
import fs from "node:fs";
import { chromium } from "playwright";

const BASE = process.env.BASE_URL ?? "http://localhost:4321";
const DATA = new URL("../data/", import.meta.url);
const PAGES = [];
for (const id of fs.readdirSync(DATA).sort()) {
  if (!fs.existsSync(new URL(`${id}/meta.json`, DATA))) continue;
  const areas = JSON.parse(fs.readFileSync(new URL(`${id}/areas.json`, DATA), "utf8")).sort((a, b) => b.requests - a.requests);
  PAGES.push(`/${id}/${areas[0].slug}/card/`);
}
PAGES.push(PAGES[0].replace(/^/, "/es"));

const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH, args: ["--no-sandbox"] } : {});
// Letter paper less Chromium's default margins is about 7.5 inches of print width at 96 px an inch.
const page = await browser.newPage({ viewport: { width: 720, height: 960 } });
await page.emulateMedia({ media: "print", colorScheme: "light" });
let problems = 0;
const check = (ok, what) => { if (!ok) { console.log(`FAIL ${what}`); problems++; } };
for (const path of PAGES) {
  await page.goto(BASE + path, { waitUntil: "load" });
  const pdf = await page.pdf({ format: "Letter", printBackground: true });
  const pages = (pdf.toString("latin1").match(/\/Type\s*\/Page[^s]/g) ?? []).length;
  const sideways = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const navShown = await page.evaluate(() => [...document.querySelectorAll(".site-nav, .skip")].some((el) => el.offsetParent !== null));
  check(pages === 1, `${path} prints on ${pages} pages`);
  check(sideways <= 1, `${path} is ${sideways}px too wide when printed`);
  check(!navShown, `${path} prints the site navigation`);
  if (process.env.SHOTS) {
    fs.mkdirSync(process.env.SHOTS, { recursive: true });
    await page.screenshot({ path: `${process.env.SHOTS}/${path.replaceAll("/", "_")}.png`, fullPage: true });
  }
  console.log(`${pages === 1 && sideways <= 1 && !navShown ? "ok  " : "FAIL"} ${path}: ${pages} page(s)`);
}
await browser.close();
console.log(`${PAGES.length} cards printed, ${problems} problem(s).`);
process.exit(problems ? 1 : 0);
