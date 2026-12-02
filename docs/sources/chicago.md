# Source: Chicago 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Chicago, Chicago Data Portal |
| Service | Socrata, dataset `v6vf-nfxy` on `data.cityofchicago.org` |
| Rows | 15,060,298 since July 2018; 2,265,450 filed in the last 13 months, of which 1,073,964 are read |
| Updated | Daily. Newest request on the check date: 2026-12-01 |
| License | "See Terms of Use" (the portal's terms) |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `sr_number` | |
| type | `sr_type` | |
| created | `created_date` | |
| closed | `closed_date` | |
| status | `status` | Completed, Open, Canceled |
| status_date | `last_modified_date` | |
| area | `community_area` | a number, 1 to 77; names come from the city's boundary dataset |
| agency | `owner_department` | |
| duplicate | `duplicate` | the city's own flag; flagged requests are set aside |

Never requested: `street_address`, the street parts, `zip_code`, `x_coordinate`, `y_coordinate`, `latitude`, `longitude`, `location`.

## Caveats found

- **More than half the feed is not a request for a fix.** In the three months before the check, 151,851 rows were "311 INFORMATION ONLY CALL" and 125,635 were aircraft noise complaints. Rows owned by "311 City Services" and "Aviation" are not downloaded.
- **No due date and no outcome column.** The pages show the wait and no deadline score. "Canceled" is counted as closed without the work.
- **Work the city logged for itself is left out (settled 2026-12-01).** 45% of closed graffiti requests and 18% of closed pothole requests used to close less than an hour after they were opened. The feed's `origin` and `created_department` columns explain it. Of completed graffiti requests from December 2025 to November 2026, 40,580 came in as "Mass Entry" and every one closed within the hour; graffiti from phones, the web and calls closed within the hour 1 to 3% of the time. Of potholes, 8,421 were opened by the Transportation Department itself and 76% of those closed within the hour; potholes opened by anyone else, 0%. Across every downloaded service in September to November 2026, bulk entries ("Mass Entry", "Generated In House") closed within the hour 82 to 100% of the time and requests a department opened for its own work 37%, against 10% for everything else. Those rows are a crew's record of work, not a resident waiting, so they are no longer downloaded (`where` in the city file), and the two cautions were removed. After the change, graffiti closed within the hour fell from 44% to 1.6% and potholes from 11% to 0.1% (requests filed December 2025 to November 2026); the typical pothole wait is now about 14 days. `origin` and `created_department` are named only in the filter; neither is stored.
- **The first read is taken a week at a time.** Paging one result set of a million rows slowed to a crawl; week-sized queries take about 12 seconds each.
- **Who waits longer** uses the city's own table of American Community Survey figures by community area (2023). It has no count of renters, so that comparison is not made.
- Several services here are inspections or requests, not repairs ("Sidewalk Inspection Request", "Tree Removal Inspection"). Their labels say so.

## What the city's own tools show

Not established. Chicago's 311 portal and its data portal dashboard are JavaScript applications that could not be read from the build environment. Nothing on this site claims what they do or do not offer. A person should look and record it here before any such claim is made.
