# Source: Baltimore 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | Baltimore City, via Open Baltimore (`data.baltimorecity.gov`) |
| Service | ArcGIS REST FeatureServer |
| Current year | `https://services1.arcgis.com/UWYHeuuJISiGmgXx/arcgis/rest/services/311_Customer_Service_Requests_current/FeatureServer/0` |
| Prior year | `.../311_Customer_Service_Requests_2025/FeatureServer/0` (still edited as old requests close) |
| Page limit | 2,000 rows per call |
| Rows | 1,078,071 (2026 to date), 931,325 (2025) |
| Updated | Daily. Newest request on the check date: 2026-11-29 |
| License | Not stated in the layer metadata. Attributed and linked; worth confirming with the city. |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `ServiceRequestNum` | |
| type | `SRType` | 300 distinct values; 26 mapped into 25 services |
| created | `CreatedDate` | epoch milliseconds, UTC |
| due | `DueDate` | the city's own deadline |
| closed | `CloseDate` | |
| status | `SRStatus` | 13 values, all mapped |
| status_date | `StatusDate` | drives incremental fetch |
| outcome | `Outcome` | 38 values, all mapped; blank on about 37% of rows |
| area | `Neighborhood` | matches the city's 279 Neighborhood Statistical Areas by name |
| agency | `Agency` | padded with trailing spaces |

Never requested: `Address`, `ZipCode`, `Latitude`, `Longitude`, `GeoLocation`, `PolicePost`.

## Caveats found

- The 2025 layer names its id column `ESRI_OID`; the current layer uses `RowID`. The fetcher reads the name from the layer.
- 8,620 rows in the 2025 layer have a close date earlier than their created date. They are rejected and counted.
- `Outcome` text contains non-breaking spaces ("Work could not be completed").
- `IsDeleted` exists; every row currently has 0. The filter stays in place.
- For several agencies (potholes, water, street lights, traffic) the outcome is almost always "Your issue has been reviewed and is considered closed" or blank. The record does not say whether work was done.
- `SW-HGW` (high grass and weeds) arrives 100% by "API" with no phone reports. Left out because a resident report could not be confirmed.
- Illegal dumping: most requests are closed as "Transferred" to another system.

## Resident counts and boundaries

`Neighborhood_Statistical_Area_(NSA)_Boundaries_(1)` on the same server: 279 areas with 2020 Census counts (total 585,682 residents) for population, race, Hispanic origin and housing tenure. Income is not on this layer.

## Raw sample

`pipeline/tests/fixtures/baltimore_page.json` is an unedited response page.
