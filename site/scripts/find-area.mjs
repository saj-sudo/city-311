// Exercises the find-your-area box the three ways a visitor can use it. Expects the built site on
// localhost:4321. The Census geocoder is stubbed, so no address leaves this machine during the test.
import { chromium } from "playwright";

const BASE = process.env.BASE_URL ?? "http://localhost:4321";
const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH, args: ["--no-sandbox"] } : {});
let problems = 0;
const check = (ok, what) => { console.log(`${ok ? "ok  " : "FAIL"} ${what}`); problems += !ok; };

async function open(geolocation) {
  const ctx = await browser.newContext({ geolocation, permissions: geolocation ? ["geolocation"] : [] });
  const page = await ctx.newPage();
  await page.route("https://geocoding.geo.census.gov/**", (route) => {
    const cb = new URL(route.request().url()).searchParams.get("callback");
    // The Wilson Building, 1350 Pennsylvania Ave NW: inside Ward 2.
    route.fulfill({ contentType: "application/javascript", body: `${cb}({"result":{"addressMatches":[{"coordinates":{"x":-77.0311,"y":38.8951}}]}})` });
  });
  await page.goto(BASE + "/");
  return page;
}

let page = await open();
await page.fill("#find-name", "upton");
await page.waitForSelector("#find-results a");
check((await page.textContent("#find-results li")).includes("Upton"), "typing a name lists the matching area");
await page.fill("#find-name", "zzzz");
await page.waitForSelector("#find-results li.muted");
check(true, "a name nobody has says so");

page = await open({ latitude: 38.8951, longitude: -77.0311 });
await page.click("#find-locate");
await page.waitForSelector(".find-hit");
check((await page.textContent(".find-hit")).startsWith("Ward 2"), `a location inside DC is placed in its ward (${await page.textContent(".find-hit")})`);

page = await open({ latitude: 42.3876, longitude: -71.0995 });
await page.click("#find-locate");
await page.waitForSelector(".find-hit");
check(/^Ward \d, Somerville/.test(await page.textContent(".find-hit")), `a location in Somerville is placed in its ward, from the city's shapefile (${await page.textContent(".find-hit")})`);

// Weehawken, New Jersey: inside New York's box but in none of its districts.
page = await open({ latitude: 40.7687, longitude: -74.0201 });
await page.click("#find-locate");
await page.waitForSelector(".find-hit");
check((await page.textContent("#find-status")).includes(" or near ") && (await page.textContent(".find-hit")) === "New York City", "a spot inside a city's box but between its areas names the city and asks for the area");

page = await open({ latitude: 44.0, longitude: -100.0 });
await page.click("#find-locate");
await page.waitForFunction(() => document.getElementById("find-status").textContent.length > 20 && !document.querySelector(".find-hit"));
check(true, "a location outside every city is told to type a name");

page = await open();
await page.click(".find-address summary");
await page.fill("#find-address", "1350 Pennsylvania Ave NW, Washington, DC");
await page.click("#find-address-form button");
await page.waitForSelector(".find-hit");
check((await page.textContent(".find-hit")).startsWith("Ward 2"), "an address is placed once the geocoder answers");

await browser.close();
console.log(`${problems} problem(s).`);
process.exit(problems ? 1 : 0);
