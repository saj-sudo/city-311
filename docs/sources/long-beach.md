# Source: Long Beach (Go Long Beach)

Checked live 2026-12-02.

| | |
|---|---|
| Publisher | City of Long Beach, on its open data portal |
| Service | OpenDataSoft, dataset `service-requests` on `data.longbeach.gov`, "Go Long Beach Service Requests" |
| Rows | 364,707 since September 2020; 77,143 in the 13 months before the check |
| Updated | Hourly |
| License | CC BY, per the dataset metadata |

Read through `pipeline/city311/opendatasoft.py`, the fourth reader, from the portal's export endpoint (its records endpoint stops at 10,000 rows).

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `casenumber` | |
| type | `type` | 24 values; 10 mapped into 10 services |
| created | `createddate` | with a time of day |
| closed | `closeddate` | |
| status | `status` | Closed, Closed Referred, In Progress, New, Duplicate, Cancelled |
| area | `citydistrict_c` | "CD 1" to "CD 9" on every row, shown as "District 1" to "District 9" |

Never requested: `zipcode_c`, `geolocation`, the e-scooter issue and operator columns, `observed_time`. `days_to_close` and `age_open` are the city's own arithmetic and are not needed.

## Caveats found

- **E-scooter reports are left out.** They are a sixth of the feed and every one is "Closed Referred" to the scooter company. Fireworks, business licence and food truck reports are left out too: they are enforcement, not repairs.
- **The close-date check passed.** Of requests filed December 2025 to November 2026 and closed, the share closed the same day: sidewalks 20%, street repair 16%, trees 23%, street lights 14%. Nowhere near Louisville's 99%.
- **Some repairs close within the hour.** Sidewalk repair (10%), street repair (10%), tree maintenance (12%) and vegetation (21%) close within an hour of being opened often enough that some may be crews logging their own work. The feed has no column saying who opened a request. All four carry a caution.
- **Dead animals are picked up fast** (typically within a few hours; 29% within the hour). That fits the work, so no caution.
- **No phone line.** The Go Long Beach page offers the app and the online portal and names no 311 number, so only the link is listed.
- No due date and no outcome. Five districts' graffiti counts matched the city's exactly on the check date.

## What the city's own tools show

The Go Long Beach page describes the app and links residents to this open data for "requests submitted by you and your neighbors". It shows no wait times by service. Read on the check date.
