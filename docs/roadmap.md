# Roadmap

Written 2026-12-01. Step 1 is done except the two items marked below; NYC (step 2) is next.

## Context

V1 covers Baltimore and Washington, DC: a Python pipeline, a bilingual static site, an equity page for Baltimore, docs and a memo. New York City is the next city. It roughly doubles the data and adds a third data shape, so the gaps in V1 were closed first.

## Step 0: merge to `main`

GitHub only runs scheduled workflows from the default branch, so the daily refresh starts once V1 is merged.

## Step 1: close the gaps in V1 (done 2026-12-01, except: Lighthouse is recorded in the README but not yet in CI, and the print-layout test is not written)

1. **Tests for the code that has none.** `equity()` in `pipeline/city311/metrics.py` and everything in `pipeline/city311/people.py` shipped untested. Add: thirds are cut correctly, small-population areas are dropped, a gap under 1 day or under 20% is "same", missing medians give `None`, and `shapes_svg` output is stable for a fixture polygon.
2. **A committed verification script.** Two figures were checked against the city's server by hand. Make it `scripts/verify.py`: per city, compare a stored count with the city's own count query and recompute one deadline share in plain SQL. Run it at the end of `refresh.yml`.
3. **Home picker edge case.** In `site/src/views/Home.astro` the service list is the union across cities, so "bulk trash pickup" plus a Baltimore neighborhood lands on a page with no such section. Filter the service options by the chosen city, with a no-JavaScript fallback that still works.
4. **Site basics missing:** a 404 page, `sitemap.xml`, social share tags, and `hreflang` on both language versions (only one direction is emitted now in `site/src/layouts/Base.astro`).
5. **Checks still owed:** Lighthouse on a throttled phone profile (add to `ci.yml`, record numbers in the README), and a print-layout screenshot test for a neighborhood page.
6. **Refresh hardening.** `refresh.yml` commits to whatever branch it runs on and pushes directly. Add a guard that the run only publishes when `city311 build` succeeded for every city, so one city's unmapped status can't publish a half-updated site.

## Step 2: NYC (next session)

NYC is not configuration-only. It needs one new reader, then a city file.

**New code**

- `pipeline/city311/socrata.py`: page through a Socrata dataset with `$select`, `$where`, `$order` by `:id`, `$limit`, sending an app token header. Same shape as `arcgis.iter_rows` so `fetch.py` barely changes.
- `pipeline/city311/config.py`: add `source.kind = "arcgis" | "socrata"`; `fetch.fetch_city` picks the reader by kind. Dates arrive as ISO text, not epoch milliseconds, so `fetch.to_ms` learns to parse both.
- Incremental fetch by a text timestamp column instead of `TIMESTAMP '...'` syntax.

**City file** `pipeline/cities/nyc.toml`

- Source: NYC Open Data `erm2-nwe9` (2020 to present), official portal only.
- Area: community district (59), which makes the equity comparison workable. Borough as a fallback.
- Status and outcome mapping: NYC has no outcome code, but it has an agency-written `resolution_description`. That is free text from the agency, not from residents. Plan: map the most common descriptions to fixed / no action / unspecified, and let the existing 0.5% unmapped guard in `metrics.load_requests` decide whether the mapping is good enough. If the long tail is too long, NYC ships with no outcome split, like DC, and says so.

**First thing to verify before writing any of it**

- Is the per-request due date populated well enough to score deadlines? NYC's separate service-level table (`cs9t-e3x8`) was last updated March 2024 and is not usable. If the due date field is thin, NYC leads with fix times and outcomes and shows no deadline score. The site already handles a missing score.
- Volume: about 3 million rows a year. Check fetch time and whether the Actions cache (10 GB limit) holds the database for three cities. Likely fix: fetch only the 13 months the window needs instead of whole yearly layers.
- Community district resident counts from an official NYC source (Department of City Planning). Confirm the dataset and its fields live, as I did for Baltimore's boundary layer.

**Site**

- No new page types. Check the header nav at 360px with three cities; it may need a city menu instead of three links.
- `site/scripts/a11y.mjs`: add NYC pages to the list.

**Deliverable**

A second memo, `docs/memo-nyc.md`, built on one finding the city's own request maps and the Council's district tool don't show. NYC already has several 311 tools; a specific finding is what adds something.

## Step 3: after NYC

- **Income in the equity view** once a Census API key exists: ACS 5-year tract figures, area-weighted to neighborhoods. New module, new tests, margins of error carried through.
- **Hosting:** Vercel with the existing `vercel.json`, or GitHub Pages.

## Open, not code

- A pull request to `main`, so the daily refresh can start.
- An NYC Open Data app token, stored as a GitHub Actions secret.
- A Census API key, a fluent Spanish review, resident conversations, and confirming Baltimore's data license.
- Boston is the best later addition: it publishes on-time and closure-reason fields directly. Wait until its move to a new system finishes (expected early 2027).

## Verification

- `uv run pytest`, with the new equity, people and Socrata tests. Socrata tests use a recorded real response page, like `pipeline/tests/fixtures/baltimore_page.json`.
- `scripts/verify.py` passes for all three cities.
- `node site/scripts/a11y.mjs` clean with NYC pages added.
- Lighthouse numbers recorded.
- One manual read of five NYC community district pages against the city's own portal.
