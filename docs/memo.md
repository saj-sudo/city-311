# Memo: what Baltimore's 311 record says about fix times

**Date:** December 1, 2026. **Data through:** November 29, 2026 (Baltimore), November 30 (DC). **Window:** 12 months, 341,821 Baltimore requests across 25 resident-facing services.

## The question

Baltimore's 311 portal lets a resident track one request. It does not show how long a kind of request usually takes, whether the city meets the due date it assigns, or what "closed" meant. This memo answers those three from the city's own open data.

## Findings

**1. For the core street and water services, the record cannot show whether work was done.**
Of 11,698 closed pothole requests, 30 carry an outcome saying work was completed. The other 99.7% say "reviewed and considered closed" or nothing. The same holds for water leaks (52 of 14,240), street lights (23 of 9,274) and sidewalks (1 of 999). Solid waste and housing requests, by contrast, record an outcome almost every time. This is a record-keeping gap, not evidence the work was skipped, but it means the city cannot currently report a completion rate for its most visible services.

**2. Where outcomes are recorded, a quarter to a third of alley and street cleaning requests close without the work.**
Dirty alley: 6,231 of 24,896 closed requests (25%) were closed as work not completed or no cause for action. Dirty street: 5,018 of 16,082 (31%). Typical time to close is 7 to 8 days against a 9-day deadline, so these services look on time while a large share of residents did not get the cleaning they asked for.

**3. The city meets its own deadline about half the time on potholes and water leaks, and rarely on street repair and sidewalks.**

| Service | City's deadline | Typical time | Met deadline | Open past deadline |
|---|---|---|---|---|
| Pothole | 2 days | 2.8 days | 51% | 17 |
| Water leak in the street | 2 days | 3.0 days | 49% | 911 |
| Street light out | 4 days | 2.1 days | 61% | 738 |
| Broken sidewalk | 4 days | 175 days | 34% | 941 |
| Street repair | 56 days | more than half still open | 7% | 1,618 |

A 4-day deadline on a sidewalk repair that typically takes six months is not a real promise. Either the deadline describes an inspection, in which case the request should not stay open after it, or it should be reset to something the agency can meet and residents can plan around.

**4. The slow tail is long.** One in ten street light requests takes more than 135 days, and one in ten water leaks more than 77, though the typical case closes in two or three.

**5. Most illegal dumping requests leave the system.** 5,080 of 8,619 were closed as transferred. Their fix time cannot be measured from 311 data.

**6. No consistent pattern of longer waits by neighborhood race or tenure.**
Comparing thirds of 248 neighborhoods, one service at a time: the typical wait clearly differed between the outer thirds in 3 of 25 services by share of Black residents (parking slower; vacant building and tree maintenance quicker), and in 3 of 25 by share of renters. Most services show no clear difference. This compares reported requests only. It says nothing about where problems go unreported, which research shows is skewed by income and race.

## Recommendations

1. **Require an outcome code at close for DOT and DPW water requests**, as Solid Waste and DHCD already do. One required field makes a completion rate possible.
2. **Publish deadline performance by service**, monthly. The data to do it is already public.
3. **Reset deadlines that are met less than a third of the time** (sidewalks, street repair, damaged signs) to match what the agency delivers, or split inspection from repair.
4. **Report "closed without work" as its own figure** for cleaning services. It is the number residents experience.
5. **Carry the 311 number through a transfer** so illegal dumping can be followed to an outcome.

## Limits

Closed is not verified as fixed. Deadlines are the city's own and vary by service. Request types were grouped by judgment; the groupings are in `pipeline/cities/baltimore.toml`. Full method: `docs/methodology.md`.

## Washington, DC, briefly

DC was added to test that a second city is configuration. It publishes no outcome at all, so only timing can be read: missed trash and recycling pickups meet their 2-day deadline about 4 times in 10 (typical time 4 to 5 days), and vacant building inspections 3 in 10. The two cities should not be ranked against each other; their deadlines and definitions differ.
