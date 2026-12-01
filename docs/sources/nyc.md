# Source: New York City 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of New York, NYC Open Data |
| Service | Socrata, dataset `erm2-nwe9` on `data.cityofnewyork.us` |
| Rows | About 215,000 requests in three weeks, or roughly 3.7 million a year; 1,175,114 read for the five agencies over 400 days |
| Updated | Daily |
| License | Not stated in the dataset metadata; NYC Open Data's terms of use apply |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `unique_key` | |
| type | `complaint_type` and `descriptor`, joined with " \| " | the complaint type alone is too broad ("Street Condition") |
| created | `created_date` | |
| closed | `closed_date` | |
| status | `status` | |
| status_date | `resolution_action_updated_date` | |
| area | `community_board` | written "05 BROOKLYN"; the 59 community districts are kept |
| agency | `agency` | |

Never requested: `incident_address`, `street_name`, the cross streets, `landmark`, `incident_zip`, `bbl`, the coordinates, `location`.

## Caveats found

- **Only five agencies are read**: Sanitation, Transportation, Environmental Protection, Parks, and Health. Most of the feed is noise, parking and housing complaints handled by the police and the housing agency, which are different kinds of request from the ones this site covers. Heat and hot water complaints are the obvious gap and would need their own service.
- **No deadline score.** `due_date` is filled on 632 of 215,261 recent rows.
- **No outcome split yet.** `resolution_description` holds what the agency says it did, written by the agency from set phrases, not by residents. It has not been read or mapped; until it is, the pages say the city does not publish what was done, which undersells what the city publishes.
- **Some requests close within the hour.** 24% of closed pothole requests and 20% of closed rat sightings close less than an hour after they are opened. Both carry a caution on their pages. Street lights (1%) and broken sidewalks (0%) do not show the pattern.
- **Districts that are not districts.** Codes above the 59 real districts (parks, airports, "Unspecified") are treated as no area.
- **The first read is taken a week at a time**, as for Chicago.
- **No "who waits longer" view.** The only city table of population by community district has totals and no breakdown.

## What the city's own tools show

Not established. The 311 portal is a JavaScript application, and nyc.gov refused an automated request. Nothing on this site claims what the city's tools do or do not offer. A person should look and record it here before any such claim is made.
