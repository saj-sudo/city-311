# Contributing

## A number looks wrong

That is the most useful thing you can report. Open an issue with:

- the page address
- the figure you saw, and what you expected
- how you know (the city's portal, your own request, a published report)

Do not include a street address, a request number tied to a person, or anyone's contact details.

## Adding a city

Add `pipeline/cities/<id>.toml`. Use an official city source only. Every status and outcome the city uses must be explained in the file, and each service must list the city request types it covers. Add a source note under `docs/sources/` with the endpoint, a field mapping and the caveats you found.

## Changing how a figure is computed

Change `docs/methodology.md` in the same pull request, and add a test with a case worked by hand.

## Before opening a pull request

```
uv run pytest
cd site && npm ci && npm run build
npx astro preview & node scripts/a11y.mjs
```

## What will not be accepted

- Request-level data, addresses, coordinates or resident-entered text, anywhere.
- Third-party copies or scraped versions of city data.
- Tracking, accounts or anything that collects personal data on the site.
- Figures for groups under 30 requests.
