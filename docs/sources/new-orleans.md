# Source: New Orleans 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | Orleans Parish Communication District, via the City of New Orleans open data portal |
| Service | Socrata, dataset `2jgv-pqrq` on `data.nola.gov` |
| Rows | 1,050,778 since 2019; 102,699 filed in the last 13 months. Only the last 400 days are read. |
| Updated | Daily. Newest request on the check date: 2026-11-30 |
| License | CC0 1.0 (public domain dedication), per the dataset metadata |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `service_request` | |
| type | `request_reason` | the finer of two type columns; 31 mapped into 19 services |
| created | `date_created` | |
| closed | `case_close_date` | blank on about a fifth of closed requests; see below |
| status | `request_status` | "Closed" or "Pending" |
| status_date | `date_modified` | |
| outcome | `status` | 39 values; the 38 that are not blank are all mapped |
| area | `address_councildis` | the council district letter, A to E. Despite the name it holds no address. |
| agency | `responsible_agency` | |

Never requested: `final_address`, `final_x`, `final_y`, `longitude`, `latitude`, `geocoded_column`, `contractor`, and the portal's computed region columns.

## Caveats found

- **The close time is offset from the other times.** For the same event, `case_close_date` reads five to six hours earlier than `date_modified` (close 11:01, modified 17:01 in November; a five-hour gap in summer). Filed times peak in office hours and modified times peak late morning, while close times peak between 5 and 9am and stop at 1pm, which is what a time shifted by the UTC offset looks like. We do not correct the city's clock. Instead every date is cut to a whole day, which removes the effect for all but closures in the small hours. Before this, 6,057 requests looked closed before they were filed.
- **Missing close dates.** Where a closed request has no `case_close_date`, its `date_modified` stands in. That can only overstate the wait.
- **Outcomes are read conservatively.** Only "Resolved" counts as the work being done. "Assigned to Contractor", "Inspected", "Scheduled" and similar say a step was taken, not that the problem was fixed, so they count as closed with no record of what was done. "Invalid", "Unfounded", "Gone on Arrival", cancellations and "not enough information" count as closed without the work.
- **Duplicates and referrals are closed like any other request** and marked only in `status`. "Duplicate Request" is set aside as a duplicate; "Referred to…" values count as handed to another system.
- **No due date.** The pages show the wait and no deadline score.
- Area is the council district only. Five districts are too few for a "who waits longer" comparison.
