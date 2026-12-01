# Source: Pittsburgh 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Pittsburgh, published through the Western Pennsylvania Regional Data Center (WPRDC) |
| Service | CKAN DataStore, resource `5202679a-d243-402e-b82a-63189995a942` on `data.wprdc.org` |
| Rows | 984,634 in all; 107,559 filed in the last 13 months. Only the last 400 days are read. |
| Updated | Runs several days behind. Newest request on the check date: 2026-11-25, so this city is called stale after 8 days. |
| License | Creative Commons Attribution, per the catalog entry |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `case_number` | |
| type | `subject` | 27 mapped into 22 services |
| created | `created_date_et` | text, on the city's clock |
| closed | `closed_date_et` | |
| status | `status` | 9 values, all mapped |
| status_date | `last_modified_date_et` | |
| area | `neighborhood` | 90 neighborhoods; about 1% of rows have none |
| agency | `case_owner` | |

Never requested: `street`, `street_id`, `census_tract`, `latitude`, `longitude`, `geo_accuracy`.

## Caveats found

- **Duplicates are marked in the status** ("Closed (Duplicate)", "Open (Duplicate)") and set aside.
- **No due date and no outcome column.**
- **Close dates look like repairs.** Only 3% of closed pothole requests and 7% of sidewalk ones close within a day.
- **Snow and ice requests** (17,791) close in batches about two weeks after they are filed.
- The older resource on the same catalog entry stopped in 2025; this one is the city's current system.
- WPRDC is a regional data centre run by the University of Pittsburgh that hosts the city's official open data. It is the city's own publishing route, not a third-party copy.
- A few requests carry "Block Group 1" to "Block Group 5" where the neighborhood should be; they are treated as having none.
- Outlines come from the city's Neighborhoods file on the same portal (90 neighborhoods).
- No phone number or link is listed: the 311 page address tried returned "not found", and none has been seen on the city's own site yet.
