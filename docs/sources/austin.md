# Source: Austin 311

Checked live 2026-12-02 (probe) and 2026-12-07 (first full read).

| | |
|---|---|
| Publisher | City of Austin, Texas, on the city's open data portal |
| Service | Socrata, dataset `xwdj-i9he` on `datahub.austintexas.gov`, "Austin 311 Public Data" |
| Rows | 377,980 in the 500 days before 2026-12-07; 294,931 filed from November 2025 |
| Updated | Daily |
| License | Public domain, per the dataset metadata |
| Outlines | "City of Austin Council District Boundaries", Socrata `w3v2-cj58` on the same portal (the 2022 districts) |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `sr_number` | |
| type | `sr_type_desc` | 140 values filed from November 2025; 19 mapped into 13 services |
| created | `sr_created_date` | local time, with a time of day |
| closed | `sr_closed_date` | |
| status | `sr_status_desc` | Closed, Closed -Incomplete, Duplicate (closed or open), New, Open, Pending, Work In Progress, CancelledTesting |
| status_date | `sr_status_date` | the daily run reads only what changed |
| area | `sr_location_council_district` | the district number, 1 to 10, on 97% of rows; the rest count citywide only |
| agency | `sr_department_desc` | |

Never requested: `sr_location` and every other location column (street number and name, city, zip code, county, x and y, latitude, longitude, map page and tile). The council district number is allowed by name in the privacy test.

## Caveats found

- **The close-date check (CLAUDE.md) failed for street services, so they are left out.** Share of requests filed from November 2025 that closed on the day they were filed: potholes 41%, sidewalk repair 26%, pavement failure 24%, street resurfacing 28%, curb and gutter 29%, utility cut repair 58%, traffic signal maintenance 81% and modification 55%. A sidewalk or a road surface cannot be repaired that fast, so "closed" there likely means inspected or put on a work list. Not Louisville's 99%, but the same kind of doubt. Decided 2026-12-07: Austin goes in without them, as Buffalo did without street paving.
- **Services that are in, after the first full read** (closed requests filed since December 2025, closed the same day / within an hour): street lights 16% / 3%, missed garbage 8% / 1%, recycling 4% / 1%, bulk 3% / 1%, compost and brush 2% / 1%, dirty street 33% / 11%, dead animals 47% / 17%, code officer 12% / 2%, abandoned vehicles 1% / 0%, graffiti 7% / 1%, damaged signs 12% / 5%, storm drains 42% / 5%, trees in the right of way 23% / 7%. A same-day pickup of a dead animal or debris is believable; a same-day tree job or drain clearing less so, and **trees and storm drains carry a caution** on the page.
- **Fast closes happen whatever the channel.** About 28% of requests arrive through the "Spot311 Interface" and the rest by phone, web and app. Fast closes were seen on every channel, so leaving one channel out would not settle the doubt, and nothing is left out by channel.
- **No due date and no outcome column.** The pages show the wait and no deadline score. "Closed -Incomplete" (6 requests) counts as closed without the work.
- **Parking enforcement is left out** (92% closed the same day): it is a patrol visit, not a repair.
- **Duplicates.** 9,196 requests filed from November 2025 are marked duplicate and set aside. Four "CancelledTesting" rows are set aside with them.
- Street lights are fixed by Austin Energy, the city's own utility.
- One service matched the city's own count exactly on the check date (`scripts/verify.py`).

## What the city's own tools show

The city's Austin 3-1-1 page (seen 2026-12-07) offers a phone line, 311 or 512-974-2000, an online request form, a request status lookup by number and a mobile app. It shows no time to close by service. The 311 story page on the open data portal shows request volumes, not waits.
