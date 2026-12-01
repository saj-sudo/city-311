# Source: Detroit, Improve Detroit

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Detroit (ArcGIS organisation "City of Detroit", `detroitmi`) |
| Service | ArcGIS REST FeatureServer, `improve_detroit`, layer 0 |
| Page limit | 1,000 rows per call |
| Rows | 768,267 since July 2014; 98,526 filed in the last 13 months. Only the last 400 days are read. |
| Updated | Daily. Newest request on the check date: 2026-12-01 |
| License | Not stated on the ArcGIS item. Used with attribution as public open data. |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `issue_id` | |
| type | `request_type` | 18 mapped into 15 services |
| created | `created_at` | |
| closed | `closed_at` | |
| status | `status` | Closed, Archived, Acknowledged, Open |
| status_date | `updated_at` | |
| area | `neighborhood` | 205 neighborhoods; 8% of rows have none |

Never requested: `address`, `issue_url`, `street_number`, `street_name`, `zip_code`, `address_id`, `latitude`, `longitude`.

## Caveats found

- **The requests come in through the Improve Detroit app** (built on SeeClickFix). SeeClickFix's own API is not used; this is the city's published copy, in the city's ArcGIS organisation.
- **"Archived"** (about 3% of requests) is counted as closed without the work. Most archived rows carry no close date, so their last update stands in.
- **Some types are investigations.** "Investigate Water Main Break" and "Investigate Blocked Basin" close when a crew has looked. Their labels and pages say so.
- **No due date and no outcome column.**
- The server will not group by request type, so the type list was built from a sample of rows (type, status and close date only).
- The city's reporting page refused an automated request (HTTP 403), so no phone number or link is listed.
- Types marked "DPW USE ONLY" are staff-entered and are not mapped.
