# Source: San Francisco 311

Checked live 2026-12-02 (probe) and 2026-12-07 (service choice and first full read).

| | |
|---|---|
| Publisher | San Francisco 311 (the city's 311 Customer Service Center), on DataSF |
| Service | Socrata, dataset `vw6y-z8j6` on `data.sf.gov` ("311 Cases"). `data.sfgov.org` now redirects there. |
| Rows | 957,007 filed from November 2025; about 523,500 of them in the services read |
| Updated | Daily |
| License | Open Data Commons Public Domain Dedication and License (PDDL) |
| Outlines | "Analysis Neighborhoods", Socrata `j2bu-swwd` on the same portal (PDDL); all 41 names match the feed |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `service_request_id` | |
| type | `service_name` and `service_subtype`, joined | 384 pairs filed from November 2025; 25 mapped into 11 services |
| created | `requested_datetime` | local time, with a time of day |
| closed | `closed_date` | 1% at exactly midnight overall, but 22% of street defect closures, so some of those carry a date only |
| status | `status_description` | Open or Closed |
| status_date | `updated_datetime` | the daily run reads only what changed |
| area | `analysis_neighborhood` | 41 neighborhoods, on 99% of rows; the rest count citywide only |
| agency | `agency_responsible` | |

Never requested: `address`, `street`, latitude, longitude and the point columns, the police and supervisor districts, the photo link, `service_details`, and `status_notes` (free text written per request). The portal's computed region columns are not requested either.

## What is downloaded

Only services that fix or clean something: street and sidewalk cleaning, graffiti, street and sidewalk defects, street lights, trees, sewer, damaged city property, traffic and parking signs, and abandoned vehicles. Not downloaded: the rest of parking enforcement (patrol visits that mostly close the same day), encampments, noise, Muni feedback, general requests and the city's own test entries (`source = 'Test'`). The filter is in the city file's `where`.

## Caveats found

- **The close-date check (CLAUDE.md).** Share closed on the day they were filed, requests filed from November 2025: sidewalks and curbs 3%, potholes (pavement defects) 10%, trees 14%, street lights 8%, traffic signals 16%, signs 7%, abandoned vehicles 8%, graffiti 14%, catch basins 29%. Nothing like Louisville's. Two are higher and carry a caution on the page:
  - **Dumped items and street debris, 49% the same day.** A same-day pickup is believable for this kind of work, and the city's own scorecard measures it against 48 hours; the caution points to the Controller's figure.
  - **Sewage backups, 68% the same day.** A crew can stop a backup that day, but the feed does not say whether the cause was fixed or the case was handed to the property owner.
- **Left out on purpose:** sewer water leaks (78% the same day, with nothing in the feed to say what happened), sewer odour and flooding (no matching service), litter receptacles, residential building complaints, and every parking type but abandoned vehicles.
- **No due date and no outcome column.** The pages show the wait and no deadline score. `status_notes` holds what the crew wrote, as free text per request, and is never requested.
- **Some street defect closures carry a date only** (22% at exactly midnight), so a pothole or sidewalk wait can read up to a day shorter or longer than it was.
- **Large.** About a million requests a year in total; the first read takes a week at a time, like Chicago's and New York's.

## What the city's own tools show

The city Controller's Streets, Parks and Libraries Scorecard publishes, citywide, the share of street cleaning requests answered within 48 hours, graffiti removed within 48 hours and potholes answered within 72 hours. That is three services and no neighborhoods; this site adds the rest and the neighborhood view. Decided 2026-12-07 to add San Francisco on that basis.

The city's 311 Customer Service Center page (seen 2026-12-07) lists 311, or 415-701-2311 from outside the city, online requests, a case tracker and the SF311 app. It also links to "reports and visualizations" of 311 data, which were not examined here; a person should look and record what they show.
