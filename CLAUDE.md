# city-311

How long 311 fixes take in each city, against the city's own deadline where it publishes one.
`pipeline/` (Python 3.12, uv, httpx only) reads each city's open data feed daily and writes
aggregates to `site/data/`; `site/` (Astro 5, static, English and Spanish) is built from those files.
`docs/roadmap.md` says what shipped and what is next. `docs/sources/census.md` says which cities
were looked at and why each is in or out.

## Rules that must not be broken

- **Never request addresses, coordinates or resident-entered text** from a city. Text an agency writes about
  its own work from set phrases (New York's `resolution_description`) is not resident text and may be read,
  but only named explicitly in the test's allow list. Each request carries one
  area the city assigned (neighborhood, ward, council district) and that is all. A test checks every
  city file by pattern (`pipeline/tests/test_cities.py`).
- **Never publish a group under 30 requests** (`metrics.MIN_N`). The site says "not enough to say".
- **Official city sources only.** No third-party copies, no scraping. If a portal refuses a request
  (SeeClickFix answers 403), stop; do not work around it.
- **A close date must mean something.** After the first full read of a new city, check how many closed requests
  close the same day in services where that cannot be a repair (streets, sidewalks, trees). Louisville was
  dropped for this: 99% of its street requests "closed" on the day they were filed.
- **A refusal is a refusal.** If a city's web page answers 403, do not retry with a different identity. Leave the
  detail out and list it for a hand check.
- **A caution belongs on the page.** If a figure needs a caveat to be read honestly, put it in the city file's
  `[notes]`, not only in the source note. A noted figure is never used as a home page headline.
- **Say nothing about a city's own tools that has not been seen.** Chicago's and New York's 311 sites could not
  be read from the build environment; their source notes say so.
- **Nothing is invented.** A city with no due date gets no deadline score. An outcome is "fixed" only when
  the city's own words say the work was done. A phone number or link goes in `[report]` only after it
  was seen on the city's own page.
- **The site makes no request to another site on load.** The one exception is the address lookup, which
  sends the typed address from the visitor's browser to the Census geocoder when they submit it. The
  privacy wording (method page, footer, README) must stay true to that.
- Every graphic has the same numbers in text or a table. Colour is never the only signal.
- Every string exists in English and Spanish.

## Commands

```
uv sync
uv run pytest -q
uv run city311 run [city ...]        # fetch + build; a failed city keeps its last published figures
uv run city311 build                 # recompute from the local database, no downloads
uv run python scripts/verify.py      # published figures against each city's server
uv run python scripts/probe_city.py <domain> <dataset> [--created col --type col --check ... --values ...]
uv run python scripts/outcome_phrases.py <city> [--all]   # outcome phrases not yet mapped (New York)
uv run python scripts/probe_city.py arcgis <layer URL> [same options]   # CKAN portals: query datastore_search_sql by hand
uv run python scripts/probe_city.py opendatasoft <dataset API URL> [same options]

cd site && npm ci && npm run check && npm run build && npx astro preview
# Published to GitHub Pages by .github/workflows/pages.yml. SITE_URL sets the address and the
# sub-folder; links go through href()/asset() in data.ts, never a bare "/path".
node scripts/a11y.mjs                # axe, sideways scroll, no off-origin request; all cities
node scripts/find-area.mjs           # name, location and address lookup, geocoder stubbed
node --test scripts/card.test.mjs    # the report card's picks and comparisons
node scripts/print-card.mjs          # every city's busiest report card prints on one Letter page
node scripts/lighthouse.mjs          # Lighthouse floors on six pages (fetches lighthouse with npx)
```

In the Claude Code cloud container the project's Playwright has no browser of its own: set
`CHROMIUM_PATH=/opt/pw-browsers/chromium` for the two scripts.

## Adding a city

1. Probe it and add a row to `docs/sources/census.md`, pass or fail, with the reason.
2. `pipeline/cities/<id>.toml`: source (`kind = "arcgis"`, `"socrata"`, `"ckan"` or `"opendatasoft"`), `[fields]`, `[status]`, optional
   `[outcome]`, `[outcome_state]`, `[status_outcome]`, `[area_aliases]`, `[boundaries]`, `[people]`, `[report]`, `[notes]`, and
   `[services.<slug>]` listing the city's request types. Labels come from `pipeline/services.toml`.
3. `docs/sources/<id>.md` (fields used, never requested, caveats found), a recorded real page in
   `pipeline/tests/fixtures/<id>_page.json`, a row in `NOTICE.md`.
4. `uv run city311 run <id>`, `scripts/verify.py <id>`, build the site, run both site scripts, read five
   area pages against the city's portal. Commit `site/data/<id>/` and the CSV.

## Shape of the code

- `config.py` loads a city file. `readers.py` is the one seam between `fetch.py` / `verify.py` and the
  portals (`arcgis.py`, `socrata.py`, `ckan.py`). `times.py` turns the cities' dates into UTC milliseconds using the
  city's own clock. `metrics.py` computes everything (Kaplan-Meier in `survival.py`). `people.py` reads
  boundary layers and writes map outlines plus the projection a browser needs to place a point.
  `funding.py` reads Funding Atlas. `export.py` writes the site's JSON and CSV.
- `site/src/lib/data.ts` reads the JSON at build time and holds every string. Views are in
  `site/src/views/`, graphics in `site/src/components/`, shared scales in `site/src/lib/scale.ts`.
  `site/src/lib/card.ts` holds the report card's judgments (what to single out, slower or faster than the city).
- Each city has its own working database, `data/<city>.sqlite`. None is ever committed or uploaded.
