# Data dictionary

## Download: `site/public/data/<city>-fix-times.csv`

One row per service per area, plus a `(citywide)` row per service. Groups under 30 requests are omitted.

| Column | Meaning |
|---|---|
| `city` | `baltimore` or `dc` |
| `area` | Neighborhood (Baltimore), ward (DC), or `(citywide)` |
| `service` | Service slug, defined in `pipeline/cities/<city>.toml` |
| `requests` | Requests in the last 12 months, duplicates excluded |
| `duplicates` | Duplicate reports set aside |
| `median_days`, `median_low`, `median_high` | Typical days to close and its 95% interval. Blank if more than half are still open. |
| `p90_days` | Days by which 9 in 10 had closed. Blank if not reached. |
| `city_due_days` | Typical deadline the city set, in days |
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

`meta.json` (freshness, row counts, rejected rows, sources), `services.json` (citywide figures and monthly trend), `areas.json` (figures per area, plus resident counts where published), `equity.json` (Baltimore only), `shapes.json` (area outlines as SVG paths).

## Working database: `data/city311.sqlite` (not published)

`requests(city, id, type, created_ms, due_ms, closed_ms, status, status_ms, outcome, area, agency)`. No address, coordinates or free text.
