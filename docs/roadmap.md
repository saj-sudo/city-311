# Roadmap

Rewritten 2026-12-01 after the second build-out. The first version of this file planned NYC next; that changed (see "Why not NYC yet").

## What exists

Six cities: Baltimore, Cincinnati, Kansas City (MO), New Orleans, Somerville (MA), Washington DC. A Python pipeline with two readers (ArcGIS, Socrata), a bilingual static site, an equity page for Baltimore, and a join to Funding Atlas.

Shipped in the second build-out:

- **Four cities** chosen for publishing raw 311 data without giving residents a readable account of it. The census of candidates, with a reason for every rejection, is `docs/sources/census.md`.
- **Find your part of town**: name search, on-device location, and an address lookup through the Census geocoder.
- **How to report**, on every city, area and service page, from each city's own 311 page.
- **Graphics**: "of every 10 requests, how many are done", a stepped month-by-month chart with the deadline drawn on it, a locator map on area pages, a year-long sparkline per service, a named district map for cities with few areas.
- **Money the city could apply for**, from Funding Atlas, on service pages in Maryland, Missouri and Louisiana.
- **Refresh**: one city failing no longer holds back the others.
- **Checks**: privacy test over every city file, recorded fixtures per city, `astro check` and a find-your-area browser test in CI, the accessibility sweep reads its page list from the data.

## Known gaps

- **Four new cities, not the six to ten aimed for.** Only four passed. Buffalo, Memphis and Chattanooga were not found on the Socrata catalog; Detroit was not checked; cities that publish through ArcGIS hubs have not been surveyed.
- **Cincinnati and Somerville have no map**, so location and address lookup cannot place a point there. Cincinnati: no boundary layer could be confirmed as the city's own, and the feed uses joint neighborhood names no single outline matches. Somerville: its wards are a zipped shapefile this pipeline cannot read.
- **Location lookup needs an outline to find a city.** A visitor standing in Cincinnati is told to type a name.
- **Kansas City's 311 link** could not be checked by machine (its site answered 403). **Somerville** lists only "311".
- **Funding** covers three of six cities and four kinds of work. Ohio and DC have no Funding Atlas file; Massachusetts has no matching open program.
- **The refresh still uses one database and one cache entry** for all cities. A cache miss means re-reading everything. A per-city matrix would bound that.
- **Lighthouse is still not in CI**; the numbers in the README predate this build-out. **No print screenshot test**, though the print layout exists.
- **Spanish strings added in this build-out have not had a fluent review.**

## Next, in order

1. **More cities through ArcGIS hubs.** Survey candidates the same way (`docs/sources/census.md` first). Sacramento, Minneapolis, Louisville and Detroit are the ones to look at; none has been checked.
2. **Boundaries for Cincinnati and Somerville.** Ask CAGIS and SomerStat for a service address, or add a small shapefile reader if that is the only route.
3. **A bounding box per city in the city file**, so the location lookup can say "you are in Cincinnati, pick your neighborhood" without outlines.
4. **Per-city refresh**: one database file and cache entry per city, a matrix job, a failed city opens its own issue.
5. **Income in the equity view** (ACS 5-year, block-group population centroids, pure Python). Needs a Census API key.
6. **"What changed this month"** page and feed per city.
7. **Tree cover against tree requests**, once livability-map publishes its hex layers. Nothing from that project is usable yet.

## Why not NYC yet

NYC has several 311 tools already and about three million rows a year. The cities added instead have feeds and no public account of them. The Socrata reader NYC needs now exists; what is left is an app token, a community-district area mapping and a decision on whether its free-text resolution field can be mapped.

## Decided against

- **Cross-city rankings.** "Closed" means different things in different cities, and half have no deadline.
- **SeeClickFix and Open311 cities.** One refuses automated requests; the other cannot be asked to leave out addresses and coordinates.
- **Oakland.** One request in six is cancelled with no date of any kind.
- **Using the portal's point-in-region columns or request coordinates to assign areas.** Only an area the city itself wrote on the request is used.

## Needs a person

- **Hosting**: Vercel (the existing `vercel.json`) or GitHub Pages. "Use my location" needs HTTPS. Set `SITE_URL` for canonical links and the sitemap.
- **A fluent Spanish review.**
- **January 2027**: Baltimore and DC publish one layer per year. `pipeline/cities/baltimore.toml` and `dc.toml` need the 2027 layer added by hand (DC's layer ids are arbitrary).
- A Socrata app token as the `SOCRATA_APP_TOKEN` Actions secret (optional; the refresh works without it but is throttled sooner).
- Check Kansas City's 311 link and Somerville's outside-the-city number by hand.
- Confirm Baltimore's data licence; resident conversations.
- Boston is still the best later addition once its move to a new system finishes (expected early 2027).

## Sizes, 2026-12-01

- `site/data`: 2.0 MB committed across six cities. Baltimore's `areas.json` (1 MB) changes daily; watch repository growth.
- Site: 1,035 pages, built in about 7 seconds.
- First full fetch: Baltimore (two yearly layers, over a million rows) and DC take most of the time; the four Socrata cities together took under 3 minutes.
