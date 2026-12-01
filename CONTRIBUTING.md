# Contributing

## A number looks wrong

That is the most useful thing you can report. Open an issue with:

- the page address
- the figure you saw, and what you expected
- how you know (the city's portal, your own request, a published report)

Do not include a street address, a request number tied to a person, or anyone's contact details.

## Adding a city

First probe the feed with `scripts/probe_city.py` and add a row to `docs/sources/census.md` saying whether it passes and why. A city needs an area the city itself assigned to each request (neighborhood, ward or council district), because addresses and coordinates are never downloaded.

Then add `pipeline/cities/<id>.toml`. Use an official city source only. Every status and outcome the city uses must be explained in the file, and each service must list the city request types it covers. Service labels come from `pipeline/services.toml`. Add a source note under `docs/sources/` with the endpoint, a field mapping and the caveats you found, a recorded real page under `pipeline/tests/fixtures/<id>_page.json`, and a row in `NOTICE.md`. Phone numbers and links in `[report]` must have been seen on the city's own page.

## Changing how a figure is computed

Change `docs/methodology.md` in the same pull request, and add a test with a case worked by hand.

## Before opening a pull request

```
uv run pytest
cd site && npm ci && npm run build
npm run check
npx astro preview & node scripts/a11y.mjs && node scripts/find-area.mjs
```

## What will not be accepted

- Request-level data, addresses, coordinates or resident-entered text, anywhere.
- Third-party copies or scraped versions of city data.
- Tracking, accounts or anything that collects personal data on the site.
- Figures for groups under 30 requests.
