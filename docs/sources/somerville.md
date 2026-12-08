# Source: Somerville, Massachusetts 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Somerville, SomerStat |
| Service | Socrata, dataset `4pyi-uqq6` on `data.somervillema.gov` |
| Rows | 1,243,169 since July 2015; 139,640 filed in the last 13 months, of which 59,605 are service requests. Only service requests from the last 400 days are read. |
| Updated | Daily. Newest request on the check date: 2026-11-29 |
| License | Open Data Commons Open Database License (ODbL), per the dataset metadata |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `id` | |
| type | `type` | 174 service types in the window; 26 mapped into 21 services |
| created | `date_created` | text, written `2026-11-01 08:18:00` |
| closed | `most_recent_status_date` | there is no close-date column |
| status | `most_recent_status` | Closed, Open, In Progress, On Hold |
| status_date | `most_recent_status_date` | |
| area | `ward` | 7 wards |

Never requested: `block_code` and the survey-answer columns.

## Caveats found

- **Most rows are not service requests.** 78,697 of the 139,640 are "Information" (a question answered on the phone) and 1,338 are "Feedback". Only `classification = 'Service'` is read.
- **No close-date column.** A closed request's most recent status date is when it closed. If the city edits a closed request later, that date moves and the wait looks longer than it was.
- **No due date and no outcome column.** The pages show the wait, no deadline score, and say the city does not publish what was done.
- **A third of all rows have no ward**, mostly information calls. Among service requests it is 3% (1,948 of 60,413); those count citywide and in no ward.
- Area is the ward only. Seven wards are too few for a "who waits longer" comparison.
- **Map from a 2017 shapefile.** The city publishes its wards only as a zipped shapefile (`ym5n-phxd`, public domain, Massachusetts state-plane feet). `pipeline/city311/shapefile.py` reads it in pure Python and turns it back into longitude and latitude; the outline's extent matches the city's (-71.135 to -71.073, 42.373 to 42.418). The file is from 2017. Whether the wards were redrawn after the 2020 Census has not been checked; if they were, a street near a changed line could be drawn on the wrong side. The feed's own `ward` column decides every figure; the outline is used only for the map and for "which ward am I in?".
- The figures are computed from an ODbL database. Our published totals are a produced work; the attribution is in `NOTICE.md`.
- The city's outside-the-city phone number could not be found on its 311 page on the check date, so only "311" is listed.
