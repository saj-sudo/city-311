# city-311

How long 311 fixes really take, measured against the city's own deadlines. Baltimore and Washington, DC.

Two parts:

- **`pipeline/`** A Python pipeline that reads each city's official open data feed every day, keeps only what the analysis needs, and computes fix times, deadline performance and how requests were closed.
- **`site/`** A static, bilingual (English and Spanish) site built from the pipeline's output. Phone first, no accounts, no tracking.

## What it answers that the cities' own pages do not

1. **How long, counting the ones still open.** Typical time is a Kaplan-Meier median, so slow open requests are not dropped.
2. **Did the city meet its own due date.** Judged only on requests whose date has passed.
3. **What "closed" meant.** Fixed, closed without the work, or closed with no record of what was done.
4. **Who waits longer.** The same service compared across thirds of the city, with the limits stated on the page.

Findings from the first full run are in [`docs/memo.md`](docs/memo.md).

## Run it

```
uv sync
uv run city311 run          # fetch both cities and write site/data (first run: about 15 minutes)
uv run city311 check        # exits 1 if any city's feed is more than 3 days old
uv run pytest

cd site && npm ci && npm run build && npx astro preview
node scripts/a11y.mjs       # axe + sideways-scroll check at 360, 768 and 1280px, light and dark
```

Measured 2026-12-01 with Lighthouse's default throttled-phone profile, on the home, neighborhood and service pages: performance 100, accessibility 100, best practices 100, SEO 90 (it wants full addresses, which need `SITE_URL` set at build time). Pages weigh 49 to 67 KB.

```
uv run python scripts/verify.py   # checks published figures against each city's server by a second path
```

`.github/workflows/refresh.yml` runs the pipeline daily and commits the new figures. It opens an issue if a feed stalls or the run fails.

## Add a city

Add `pipeline/cities/<id>.toml`: the layer URLs, which column is which, what each status and outcome means, and which request types make up each service. DC was added this way. The loader refuses a file with an unexplained status, and a run stops if the city starts using one.

Two things DC needed that became general features, not DC code: a status that carries its own outcome ("Canceled"), and reading each layer's id column from the layer itself.

## Data and privacy

Sources are the cities' official portals only. What comes next is in [`docs/roadmap.md`](docs/roadmap.md). See [`docs/sources/`](docs/sources/), the [methodology card](docs/methodology.md) and the [data dictionary](docs/data-dictionary.md).

The pipeline never requests street addresses, coordinates or resident-entered text. The working database is gitignored. Only neighborhood-level aggregates with 30 or more requests are published.

## License

Code is MIT. Writing and computed figures are CC BY 4.0. Source data belongs to the cities. Details in [`NOTICE.md`](NOTICE.md). To report a wrong number or add a city, see [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Not official

An independent project. Not affiliated with Baltimore City or the District of Columbia.
