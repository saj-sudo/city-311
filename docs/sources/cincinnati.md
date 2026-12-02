# Source: Cincinnati 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Cincinnati, via CincyInsights |
| Service | Socrata, dataset `gcej-gmiw` on `data.cincinnati-oh.gov` |
| Rows | 2,197,000 since 2000; 177,598 filed in the last 13 months. Only the last 400 days are read. |
| Updated | Rows last updated 2026-11-28; newest request 2026-11-26. The feed runs a few days behind, so this city is called stale after 7 days, not 3. |
| License | Public Domain, per the dataset metadata |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `sr_number` | |
| type | `sr_type_desc` | 434 values in the window; 38 mapped into 22 services |
| created | `date_created` | date only |
| due | `planned_end_date` | filled on every row |
| closed | `date_closed` | date only |
| status | `sr_status` | 21 values, all mapped |
| status_date | `date_status_change` | date only |
| area | `community_council_neighborhood` | 71 values; "N/A" is treated as no area |
| agency | `dept_name` | |

Never requested: `address`, `location`, `zipcode`, `nearest_parcel_no`, `street_no`, `street_name`, `latitude`, `longitude`, `user_id` and the rest.

## Caveats found

- **Dates have no time of day.** Waits are whole days; a request closed the day it was filed shows as "under a day".
- **Open or closed follows the city's own flag.** Each `sr_status` was checked against `sr_status_flag` in the same feed: CLOSED, CLOS-NO, CLOS-RI and ABAT-OWN are closed, DUPLICAT is a duplicate, everything else is open. What CLOS-NO and ABAT-OWN mean for whether work was done is not documented in the feed, so no outcome is claimed.
- **No outcome column.** The pages say the city does not publish what was done.
- **Joint neighborhood names.** About 3% of requests carry two names, such as "Hyde Park - Oakley". They are kept as the city wrote them and mostly fall under the 30-request floor.
- **Map** (from 2026-12-01): community council outlines from CAGIS, the Cincinnati Area GIS the city runs with Hamilton County (`cagisonline.hamilton-co.org`, `Cincinnati/CommunityCouncilEdits`). The layer draws the joint councils the feed uses ("Hyde Park - Oakley") as single areas. Outlines only; no request data is involved.
- Code-enforcement types ("Building, residential") run for months by design; their deadline is a year and has not come due for most of the window.
