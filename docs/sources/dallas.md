# Source: Dallas 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Dallas, 311 Customer Service, via Dallas OpenData |
| Service | Socrata, dataset `d7e7-envw` on `www.dallasopendata.com` |
| Rows | 2,725,332 since October 2020; 458,807 filed in the last 13 months. Only the last 400 days are read. |
| Updated | Daily. Newest request on the check date: 2026-12-01 |
| License | Open Data Commons Public Domain Dedication and License (PDDL), per the dataset metadata |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `service_request_number` | |
| type | `service_request_type` | 25 mapped into 16 services |
| created | `created_date` | |
| due | `overall_service_request_due_date` | filled on 73% of rows |
| closed | `closed_date` | |
| status | `status` | 9 values, all mapped |
| status_date | `update_date` | |
| outcome | `outcome` | 49 values; blank on a third of rows |
| area | `city_council_district` | 14 districts |
| agency | `department` | |

Never requested: `address`, `lat_location`.

## Caveats found

- **Outcomes are read conservatively.** "Work Completed", "Service Complete", "Repair completed" and three similar phrases count as the work being done. "Investigation Complete", "Final Results" and "Information Provided" say the case was handled, not that the problem was fixed, so they count as closed with no record of what was done. "No Action Required", "Work Could not be Completed", "No Violation Found" and the like count as closed without the work.
- **Duplicates and referrals** are marked in the status ("Closed (Duplicate)", "Closed (Transferred)") and sometimes only in the outcome ("Duplicate Request", "Request Transferred"). Both routes are honoured.
- **A quarter of requests have no due date.** They are timed but not scored against a deadline.
- The largest type by far, "Code Concern", is not mapped: it covers too many different complaints to call one service.
- Area is the council district only. Fourteen districts are too few for a "who waits longer" comparison.
