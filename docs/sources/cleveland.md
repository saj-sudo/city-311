# Source: Cleveland 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Cleveland, Cleveland Open Data (ArcGIS account `opendataCLE`) |
| Service | ArcGIS REST FeatureServer, `Data_311`, layer 0 |
| Page limit | 2,000 rows per call |
| Rows | 195,523 since 2024-02-28; 95,184 filed in the last 13 months. Only the last 400 days are read. |
| Updated | Daily. Newest request on the check date: 2026-11-30 |
| License | Open Database License (ODbL), per the ArcGIS item |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `service_request_id` | |
| type | `service_name` | 61 values in the window; 19 mapped into 15 services |
| created | `requested_datetime` | |
| due | `target_date` | filled on 98% of rows |
| closed | `closed_date` | |
| status | `status_description` | Open or Closed |
| status_date | `updated_datetime` | |
| area | `neighborhood` | 34 neighborhoods; 0.3% of rows have none |
| agency | `agency_responsible` | |

Never requested: `address`, `parcelpin`, `lat`, `long`, and the ward columns.

## Caveats found

- **No outcome column.** The pages say the city does not publish what was done.
- **High grass has no deadline** in the feed, so it shows a wait and no deadline score.
- **Outlines** come from the same account's Neighborhood Profiles layer, which repeats each neighborhood once per census year; the 2024 rows are used. It has no outline for "Hopkins" (the airport), which has too few requests to show anyway.
- The feed also carries three versions of the ward (2014, current, 2026). Neighborhood is used because it is finer and does not change with redistricting.
- The figures are computed from an ODbL database. Our published totals are a produced work; the attribution is in `NOTICE.md`.
