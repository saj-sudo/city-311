# Data dictionary

## Download: `site/public/data/<city>-fix-times.csv`

One row per service per area, plus a `(citywide)` row per service. Groups under 30 requests are omitted.

| Column | Meaning |
|---|---|
| `city` | The city id, as in `pipeline/cities/<id>.toml` |
| `area` | Neighborhood, ward or council district as the city assigns it, or `(citywide)` |
| `service` | Service slug, defined in `pipeline/services.toml` and mapped per city in `pipeline/cities/<city>.toml` |
| `requests` | Requests in the last 12 months, duplicates excluded |
| `duplicates` | Duplicate reports set aside |
| `median_days`, `median_low`, `median_high` | Typical days to close and its 95% interval. Blank if more than half are still open. |
| `p90_days` | Days by which 9 in 10 had closed. Blank if not reached. |
| `city_due_days` | Typical deadline the city set, in days. Blank for cities that publish no due date. |
| `judged_against_due_date` | Requests whose due date has passed |
| `met_due_date` | Of those, closed on or before the date |
| `share_on_time` | `met_due_date / judged_against_due_date`. Blank under 30 judged. |
| `closed` | Closed requests (not duplicates, not transfers) |
| `fixed` | Closed, record says the work was done |
| `closed_without_work` | Closed, record says the work was not done |
| `closed_no_detail` | Closed, record does not say |
| `transferred` | Handed to another system |
| `still_open`, `open_past_due` | Open at the as-of time; of those, past the due date |

## Site data: `site/data/<city>/`

`meta.json` (freshness, row counts, rejected rows, sources), `services.json` (citywide figures and monthly trend), `areas.json` (figures per area, plus resident counts where published), `equity.json` (Baltimore only), `shapes.json` (area outlines as SVG paths, with `names` and `proj`), `funding.json` (where Funding Atlas covers the state).

- `services.json[].city.done_by`: `[day, share closed by that day]` pairs from the Kaplan-Meier curve, stopping where requests have not been watched long enough. Citywide only.
- `services.json[].what`, `what_es`, `funding`: one sentence on what counts as the service, and the Funding Atlas category of grants that could pay for the work (blank for most).
- `meta.json`: `state`, `has_deadlines`, `day_precision` (waits counted in whole days), `stale_after_days`, `report` (the city's 311 phone and site, with the date they were checked).
- `shapes.json.proj`: `{min_lon, max_lat, kx, ky}`. A point is placed with `x = (lon - min_lon) * kx`, `y = (max_lat - lat) * ky`, which is how the site answers "which area am I in?" in the browser.
- `funding.json`: `by_category` lists open or forecast state programs a city or county government may apply for: title, agency, status, closing date, the agency's page. Records are ODbL (see `NOTICE.md`).

The site also serves `/data/places.json` (city and area names for the search box) and `/data/<city>-shapes.json` (outlines and `proj`), both built from the files above.

## Working database: `data/city311.sqlite` (not published)

`requests(city, id, type, created_ms, due_ms, closed_ms, status, status_ms, outcome, area, agency)`. No address, coordinates or free text.
