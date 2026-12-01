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
- **Some requests close within the hour.** 45% of closed graffiti requests and 18% of closed pothole requests close less than an hour after they are opened (75% and 20% within a day). Both carry a caution on their pages. Street lights, rodent baiting and cart maintenance do not show the pattern.
- **The first read is taken a week at a time.** Paging one result set of a million rows slowed to a crawl; week-sized queries take about 12 seconds each.
- **Who waits longer** uses the city's own table of American Community Survey figures by community area (2023). It has no count of renters, so that comparison is not made.
- Several services here are inspections or requests, not repairs ("Sidewalk Inspection Request", "Tree Removal Inspection"). Their labels say so.

## What the city's own tools show

Not established. Chicago's 311 portal and its data portal dashboard are JavaScript applications that could not be read from the build environment. Nothing on this site claims what they do or do not offer. A person should look and record it here before any such claim is made.
