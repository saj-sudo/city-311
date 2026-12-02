# Source: Buffalo 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Buffalo, Division of Citizen Services, on the city's open data portal |
| Service | Socrata, dataset `3tj7-3tdz` on `data.buffalony.gov`, "311 Service Requests (May 2024 - Present)" |
| Rows | 214,561 since May 2024; 92,548 in the 13 months before the check |
| Updated | Daily |
| License | Public Domain U.S. Government, per the dataset metadata |

The older dataset `whkc-e5vr` (2008 to May 2024) stopped updating on 2024-05-29 and is not read.

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `casenumber` | |
| type | `type` | 167 values; 31 mapped into 22 services |
| created | `createddate` | with a time of day |
| closed | `closeddate` | |
| status | `status`, folded with `duplicate_request` | a request the city flags as a repeat of an earlier one is set aside as a duplicate, whatever its status |
| area | `planningneighborhood` | the 35 planning neighborhoods, on 99.5% of rows; "UNKNOWN" counts citywide only |
| agency | `department` | |

Never requested: `reportedlocation`, `street`, `secondarystreet`, the assessment and property numbers, latitude, longitude, `location` and the census columns. `statusdescription` is one set sentence per request type ("Public Works has responded to this case."), not what was done, so it is not read.

## Caveats found

- **No due date and no outcome.** The pages show the wait and no deadline score. "Cancelled" (one request) is counted as closed without the work.
- **The close-date check passed.** Of requests closed from December 2025 to November 2026, the share closed the same day they were filed: sidewalks 1%, tree trimming and removal 2%, street lights 1%, street repair (cave-ins) 11%, fallen trees 20%. Nothing like Louisville's 99%.
- **Potholes and illegal dumping close fast.** 13% of potholes and 15% of illegal dumping reports close within the hour (36% and 37% the same day). Some may be crews logging their own work; the feed has no column that says who opened a request. Both carry a caution on the page.
- **Street paving requests are left out.** 54% close the same day, with no word on what was done.
- **Street lights are fixed by National Grid**, the electric utility, not the city. More than one in ten are still open after a year, so no slow-end figure is given.
- **Duplicates.** 2,323 requests carry the city's duplicate flag; they are set aside, as everywhere on this site.
- **No status-change date**, so every daily run re-reads the 500-day window (about three calls).
- Five neighborhoods' missed-trash counts matched the city's own count exactly on the check date.

## What the city's own tools show

Not established. The city's 311 page (buffalony.gov/311) refused an automated request (HTTP 403) on the check date, so no phone number or link is listed and nothing on this site claims what the city's tools offer. The open data portal has maps and filtered views of 311 requests but no page of time to close by service. A person should look at the 311 page and record what it shows here.
