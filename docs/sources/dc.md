# Source: Washington, DC 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | DC Office of Unified Communications and OCTO, via Open Data DC |
| Service | ArcGIS REST MapServer |
| Layers | `https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/ServiceRequests/MapServer/21` (2026), `/18` (2025) |
| Page limit | 1,000 rows per call |
| Rows | 472,015 (2026 to date), 440,600 (2025) |
| Updated | Daily. Newest request on the check date: 2026-11-30 |
| License | CC BY 4.0 per the data.gov catalog entry; not re-verified on the portal |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `SERVICEREQUESTID` | |
| type | `SERVICECODEDESCRIPTION` | 129 values; 24 mapped into 22 services |
| created | `ADDDATE` | |
| due | `SERVICEDUEDATE` | |
| closed | `RESOLUTIONDATE` | |
| status | `SERVICEORDERSTATUS` | 9 values, all mapped |
| status_date | `EDITED` | |
| area | `WARD` | 8 wards |
| agency | `ORGANIZATIONACRONYM` | |

Never requested: `STREETADDRESS`, `DETAILS`, `LATITUDE`, `LONGITUDE`, `XCOORD`, `YCOORD`, `ZIPCODE`, `INSPECTORNAME`.

## Caveats found

- **No outcome column.** DC publishes that a request closed, not what was done. The only signal is the status "Canceled", which we count as closed without the work.
- `STATUS_CODE` is empty on every row. `SERVICECALLCOUNT` is 1 on every row, so it does not identify duplicates; the "(Duplicate)" statuses do.
- Area is the ward only. Eight wards are too few to compare groups of neighborhoods, so DC has no "who waits longer" page. A neighborhood view would need request coordinates, which we have chosen not to download.
- Street and sidewalk repair carry deadlines of about 388 days. With one year of data none has come due, so no deadline score is shown.
