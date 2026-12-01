# Source: Kansas City, Missouri 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Kansas City, 311 Call Center, via Open Data KC |
| Service | Socrata, dataset `d4px-6rwg` on `data.kcmo.org` |
| Rows | 858,852 since February 2021; 168,199 filed in the last 13 months. Only the last 400 days are read. |
| Updated | Daily. Newest request on the check date: 2026-11-30 |
| License | Public Domain, per the dataset metadata |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `reported_issue` | filled and distinct on every row (`workorder_` is only 68% filled) |
| type | `issue_type` and `issue_sub_type`, joined with " \| " | 39 pairs mapped into 23 services. Neither alone says what was asked for: "Outage" appears under more than one kind |
| created | `open_date_time` | |
| closed | `resolved_date` | date only |
| status | `current_status` | 9 values in two spellings, all mapped |
| status_date | `last_updated` | |
| area | `council_district` | 6 districts; 5% of rows have none |
| agency | `department_work_group` | |

Never requested: `incident_address`, `latitude`, `longitude`, `lat_long`, `additional_questions`, and the portal's computed region columns.

## Caveats found

- **No due date.** The city publishes no deadline per request, so the pages show the wait and no deadline score.
- **The resolved date has no time of day** while the opened date does. Compared as given, a request fixed the afternoon it was filed looks closed before it was opened. Both are cut to whole days.
- **No outcome column.** The one thing the status says is "canceled" (10,785 in the window, all with a date), counted as closed without the work. "referred" is counted as handed to another system.
- Area is the council district only. Six districts are too few for a "who waits longer" comparison.
- Several types are marked for staff use ("SW USE ONLY…"). Only the dead-animal one is mapped, because it is where those requests actually sit.
- The city's own site refused an automated request (HTTP 403) on the check date, so the 311 page address in the city file was not confirmed by this project. Check it by hand.
