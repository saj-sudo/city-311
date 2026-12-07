# city-311

How long 311 fixes really take, measured against the city's own deadlines where it publishes them. Nineteen cities: Austin, Baltimore, Buffalo, Chicago, Cincinnati, Cleveland, Dallas, Detroit, Kansas City (MO), Long Beach (CA), Nashville, New Orleans, New York City, Pittsburgh, Sacramento, San Antonio, San Francisco, Somerville (MA) and Washington, DC. Which cities were considered and why each is in or out: [`docs/sources/census.md`](docs/sources/census.md).

Two parts:

- **`pipeline/`** A Python pipeline that reads each city's official open data feed every day, keeps only what the analysis needs, and computes fix times, deadline performance and how requests were closed.
- **`site/`** A static, bilingual (English and Spanish) site built from the pipeline's output. Phone first, no accounts, no tracking.

## What it answers that the cities' own pages do not

1. **How long, counting the ones still open.** Typical time is a Kaplan-Meier median, so slow open requests are not dropped.
2. **Did the city meet its own due date.** Judged only on requests whose date has passed.
3. **What "closed" meant.** Fixed, closed without the work, or closed with no record of what was done.
4. **Who waits longer.** The same service compared across thirds of the city, with the limits stated on the page.

5. **How old the backlog is, and whether things are getting slower.** Open requests split by how long they have waited, and a plain sentence where a service is clearly slower or faster than the same month a year ago.
6. **Which department.** The same figures per responsible department on each city page.
7. **A one-page report card** for every neighborhood, ward or district, laid out to print and bring to a meeting.
   **What changed this month**, for every area and city, with an Atom feed: services clearly slower or faster than a year earlier, and what entered or left the backlog of requests open over 90 days. No accounts and no email addresses; a feed reader does the checking.
8. **How to find your part of town and how to report a problem.** Name search, your location or an address finds your neighborhood, ward or district; every page links to the city's own 311 line and site.
9. **What could pay for a fix.** Where [Funding Atlas](https://saj-sudo.github.io/funding-atlas/) covers the state, a service page lists open state programs a city government could apply for.

Findings from the first full run are in [`docs/memo.md`](docs/memo.md).

## Run it

```
uv sync
uv run city311 run          # fetch every city and write site/data (the first run is long: Baltimore alone is over a million rows)
uv run city311 check        # exits 1 if any city's feed is older than its limit (3 days for most)
uv run pytest

cd site && npm ci && npm run build && npx astro preview
node scripts/a11y.mjs       # axe + sideways-scroll check at 360, 768 and 1280px, light and dark, every city
node scripts/find-area.mjs  # the find-your-area box: name, location, address (geocoder stubbed)
```

Measured 2026-12-07 with Lighthouse 13's default throttled-phone profile on the home, city, neighborhood, report card and service pages: performance 91 to 100 (the city page is the slowest), accessibility 100, best practices 100, SEO 90 (it wants full addresses, which need `SITE_URL` set at build time). Pages weigh 48 to 73 KB. CI runs the same check on every pull request (`site/scripts/lighthouse.mjs`) and fails below performance 85, accessibility 100, best practices 100 or SEO 90. It also prints every city's busiest report card to PDF and fails if one runs past a single Letter page (`site/scripts/print-card.mjs`).

```
uv run python scripts/verify.py [city ...]   # checks published figures against each city's server by a second path
```

`.github/workflows/refresh.yml` runs the pipeline daily, one job per city with its own working database (`data/<city>.sqlite`), and commits the new figures. A city that fails keeps its last published figures while the others update, and an issue is opened.

## Where it is published

GitHub Pages, from `.github/workflows/pages.yml`: the daily refresh calls it after committing, and it also runs when site code changes on `main`. `SITE_URL` (a repository variable) is the site's full address; without it the project address `https://<owner>.github.io/<repo>/` is used, and every link, download and data file is built under that folder. To try a sub-folder build locally: `SITE_URL=https://example.org/city-311/ npm run build && npx astro preview`, then `BASE_URL=http://localhost:4321/city-311 node scripts/a11y.mjs`.

## Add a city

Probe the feed first (`scripts/probe_city.py`) and record the result in `docs/sources/census.md`. Then add `pipeline/cities/<id>.toml`: the layer URLs, which column is which, what each status and outcome means, and which request types make up each service. DC was added this way. The loader refuses a file with an unexplained status, and a run stops if the city starts using one.

Two things DC needed that became general features, not DC code: a status that carries its own outcome ("Canceled"), and reading each layer's id column from the layer itself.

## Data and privacy

Sources are the cities' official portals only. What comes next is in [`docs/roadmap.md`](docs/roadmap.md). See [`docs/sources/`](docs/sources/), the [methodology card](docs/methodology.md) and the [data dictionary](docs/data-dictionary.md).

The pipeline never requests street addresses, coordinates or resident-entered text. The working database is gitignored. Only neighborhood-, ward- or district-level aggregates with 30 or more requests are published.

On the site, searching by name and "Use my location" are worked out in the visitor's browser against public boundary outlines; nothing is sent anywhere. The address lookup is the one exception: when a visitor submits it, their browser sends the typed address to the US Census Bureau's geocoder. This project never receives it.

## License

Code is MIT. Writing and computed figures are CC BY 4.0. Source data belongs to the cities. Details in [`NOTICE.md`](NOTICE.md). To report a wrong number or add a city, see [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Not official

An independent project. Not affiliated with any of the cities it covers.
