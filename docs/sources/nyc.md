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
| outcome | `resolution_description` | what the agency says it did; mapped by hand in `pipeline/cities/nyc-outcomes.toml` (115 phrases for the five agencies, 23 for heat and hot water) |

Never requested: `incident_address`, `street_name`, the cross streets, `landmark`, `incident_zip`, `bbl`, the coordinates, `location`.

## Caveats found

- **Five agencies are read in full, and the housing agency for heat and hot water only**: Sanitation, Transportation, Environmental Protection, Parks and Health, plus Housing Preservation and Development's `HEAT/HOT WATER` complaints.
- **Heat and hot water (added 2026-12-01).** 348,545 complaints from December 2025 to November 2026, 326,532 of them closed. All 23 closing phrases were read and mapped. A third (104,290) say the building-wide condition was already reported by another tenant: duplicates. Of the rest, 47% say heat was restored or the condition corrected (told by an occupant on the phone or at the door, or seen by an inspector), 33% closed without the work (no access, no violation found, heat not required because it was above 55 °F outside) and 20% do not say (a violation was issued, which gives the owner time; "conducted or attempted to conduct an inspection"). Only 12% close the same day, which fits a building whose boiler comes back that day rather than a ticket passed on. The city does not restore heat, the landlord does, so the wait is the time until the housing department closed the complaint, and the page says so. Counted as "fixed" because the agency's own words say the condition was corrected; the words report what a tenant said, which is the hard call here.
- **Noise and parking are left out, deliberately.** They are most of the feed (627,894 illegal parking and 405,561 residential noise complaints in a year), all handled by the police. 99.5% of both close within a day, and every closing sentence describes a police response ("responded… and observed no criminal violation upon their arrival", "issued a summons"). Nothing is repaired and the wait would read "under a day" everywhere. They do not fit a site about how long fixes take.
- **No deadline score.** `due_date` is filled on 632 of 215,261 recent rows.
- **Outcomes come from the agencies' own closing sentences.** `resolution_description` is written by the agency from a fixed set of phrases, not by residents. In the covered services 473,809 closures carry 221 distinct phrases; the 115 most common were read one by one and mapped, leaving 0.18% of closures unmapped (counted as "no record of what was done"). Agencies add phrases over time, so New York tolerates up to 2% unmapped before it stops updating; `scripts/outcome_phrases.py nyc` lists what is new.
- **A closure with a promise is not counted as closed.** Phrases such as "created a work order… can take up to a year or more" (10,973 tree requests) or "expected to be repaired in 30 days" close the ticket before the work. They are counted as handed on, so the wait keeps running instead of ending at a closure that fixed nothing. Referrals to another agency are treated the same way. This is why 19,028 of 28,880 street repair requests count as handed on.
- **Street lights and traffic signals say nothing.** Every closure reads "status for this request is available on the Department of Transportation's website", so their pages say the record does not say what was done.
- **Duplicates were hiding in the fast closures.** 16,846 pothole requests closed within an hour of being opened were closed as duplicates of an earlier report. With those set aside, potholes typically close in about 2 days and 83% of closures say the problem was repaired.
- **Rat complaints close on inspection.** A closure records what the inspector found, not whether the rats are gone; more than half record violations and a follow-up. The page says so.
- **Abandoned vehicles mostly end elsewhere.** Sanitation removes only vehicles with no plates; 13,844 reports were passed to the police and most of the rest closed because the owner claimed the vehicle or it had moved. The page says so.
- **Districts that are not districts.** Codes above the 59 real districts (parks, airports, "Unspecified") are treated as no area.
- **The first read is taken a week at a time**, as for Chicago.
- **No "who waits longer" view.** The only city table of population by community district has totals and no breakdown.

## What the city's own tools show

Not established. The 311 portal is a JavaScript application, and nyc.gov refused an automated request. Nothing on this site claims what the city's tools do or do not offer. A person should look and record it here before any such claim is made.
