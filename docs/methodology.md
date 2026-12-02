# Methodology card

**What this measures.** For resident-facing 311 services in Baltimore and Washington, DC: time from report to close, whether the city met its own due date, and what the record says happened at close. Window: the last 12 months of requests, as of the newest request in the feed.

**Unit.** One service request. Reported citywide per service and per area (Baltimore neighborhood, DC ward).

| Figure | Definition |
|---|---|
| Typical time | Kaplan-Meier median of days from created to closed. Open requests are censored at the as-of time, transferred requests at the transfer time. |
| Interval | Brookmeyer-Crowley, from log-minus-log pointwise bands, 95%. |
| One in ten takes longer than | Kaplan-Meier 90th percentile. Blank when fewer than 9 in 10 have closed. |
| City's deadline | Median of (due date minus created date) for the group. |
| Met deadline | Among requests whose due date has passed: closed on or before it. Late or still open counts as missed. Wilson 95% interval. Shown only with 30 or more judged requests. |
| How they closed | Share of closed requests whose record says: work done; closed without the work; no record of what was done. |

**Cities with no due date.** Chicago, Detroit, Kansas City, Nashville, New Orleans, New York, Pittsburgh and Somerville publish no usable deadline per request. Their pages show the wait and no deadline score; nothing is put in its place.

**Whole days.** Where a city publishes some dates without a time of day (Cincinnati, Kansas City) or its close times are offset from its other times (New Orleans, see `sources/new-orleans.md`), every date is cut to the start of its day on the city's clock and waits are whole days. Dates given as text with no zone are read on the city's own clock.

**Of every 10, how many are done.** The share closed by day 1, 7, 30, 90 and 180 from the same Kaplan-Meier curve, as a count out of ten. "10 of 10" is said only at 99.5% or more; below that the count stops at 9.

**Outcomes read from words.** Where a city writes how a request ended in its own words (New Orleans, Dallas, New York), only wording that says the work was done counts as fixed. "Assigned", "inspected" or "scheduled" count as no record of what was done. A value that marks a duplicate or a hand-off moves the request to that group. In New York a closure that only promises later work ("created a work order", "expected to be repaired in 30 days") is treated as a hand-off, so the request is still waiting, not closed. New York's phrases are mapped one by one in `pipeline/cities/nyc-outcomes.toml`; up to 2% of closures may carry a phrase not yet mapped, counted as no record of what was done.

**Missing close dates.** New Orleans leaves the close date blank on about a fifth of closed requests; the last-modified date stands in, which can only overstate the wait. Somerville has no close-date column, so a closed request's last status date is its close.

**Money the city could apply for.** On a service page, open or forecast state programs from Funding Atlas that a city or county government may apply for, in the category matched to the service in `pipeline/services.toml` (transportation, water, housing, parks). It says nothing about whether the city has applied, and none of it is aid to residents.

**How old the backlog is.** Of the requests still open at the as-of time, how many were filed more than 30 and more than 90 days earlier. Shown only where 30 or more are open.

**Slower or faster than a year ago.** The Kaplan-Meier median for requests filed in the latest full month, against the same month one year earlier. "Slower" or "faster" is said only when the two 95% intervals do not overlap and the gap is at least a day and at least a fifth of the earlier wait; otherwise "about the same". Nothing is said when the earlier month was not held in full or either month has fewer than 30 requests.

**By department.** Each responsible department's requests across every covered service, summarized like any other group. Departments do different work, so this compares a department with its own deadline, not with another department. Shown when a city names at least two departments with 30 or more requests.

**When most requests are handed on.** Where more than half of a service's requests were transferred to another department or system (citywide, or in the area shown), the figure gets a caution by rule: the wait is worked out from the rest and may understate the work. A figure with a caution, written or by rule, is never a headline. The threshold is `TRANSFER_CAUTION` in `site/src/lib/card.ts`, mirrored in `pipeline/city311/metrics.py`.

**What changed this month.** Once a month, per city and per area: the Kaplan-Meier median for requests filed in the last three full months against the same three months a year earlier, by the same rule as above (95% intervals apart, gap of at least a day and a fifth of the earlier wait, at least 30 requests on each side). Three months rather than one because a single month leaves most areas under 30 requests. Only "slower" and "faster" are listed. The old backlog: requests that passed 90 days open during the month, and requests already older than 90 days that were closed or handed on during it, counted among requests filed in the 12 months before the month ended; listed when at least five moved. Nothing is said about a group whose 12-month figure is "not enough to say", and a figure with a caution is never a headline. Past months are kept in `site/data/<city>/changes.json` (12 months), because the working databases are not kept.

**The report card.** One page per area with its eight busiest services. "Slower" or "faster" than the city is said only when the area's and the city's 95% intervals do not overlap and the gap is at least a day and a fifth of the citywide wait. Up to three figures are singled out by rule: the deadline missed most (below 80% kept), or the slowest service where there are no deadlines; the largest backlog over 90 days (at least 10); and the clearest "slower than the city". A figure that carries a caution is never singled out.

**Cautions.** Where a figure cannot be read at face value, the city file carries a note that is printed beside it, and that figure is kept off the home page.

**Set aside.** Duplicates (counted, not timed). Information calls and city-initiated work (not covered). Rows with no id, no created date, or a close date before the created date (rejected and counted in `meta.json`).

**Suppression.** Any group under 30 requests shows no figure.

**Who waits longer (Baltimore, Chicago).** For Chicago the counts are the city's own American Community Survey table by community area, which has no renter count, so that measure is skipped there. Neighborhoods with 200 or more residents are ranked by a measure (share Black, share Hispanic or Latino, share of occupied homes rented; 2020 Census counts published by the city) and cut into thirds. Each third's requests are pooled and summarized as above, one service at a time. A difference is reported only when the outer thirds' median intervals do not overlap **and** the gap is at least 1 day **and** at least 20% of the wait.

## Limits

- **Closed is not fixed.** Nothing here verifies work on the street. For several Baltimore agencies and all of DC the record does not say what was done.
- **Reports are not need.** Who reports varies with income, education and race (Liu, Bhandaram and Garg 2023; Annals of Applied Statistics 2025). Reports per 1,000 residents describe reporting, not conditions.
- **Association only.** The equity comparison does not control for request volume, crew routing, housing age or anything else. It cannot say why a gap exists.
- **Thirds are coarse.** Baltimore neighborhoods are highly segregated; the top third by share of Black residents runs from 89% to 98%.
- **No income yet.** That needs the Census ACS API, which now requires a key.
- **Deadlines differ by city and service** and are set by the city. A generous deadline is easy to meet. Compare typical times, not only scores.
- **Cross-city comparison is not like for like.** Service definitions, statuses and deadlines differ. The site does not rank cities.
- **Type mapping is a judgment call.** Each service lists the city request types it includes, on its page and in `pipeline/cities/`.
- **A fast close is not always a fast fix.** Some systems close a ticket when it is handed to a crew. A city whose close dates mostly match its filing dates is left out altogether (Louisville), and single services that look that way are dropped (Nashville's tree maintenance). Where it is less clear, the source note says so (San Antonio's potholes).
- **Districts are large.** Dallas, Kansas City, Nashville, New Orleans, San Antonio, Somerville and DC publish a council district or ward, not a neighborhood. A district figure can hide large differences inside it.
- **Recent months move.** As slow requests close, a recent month's typical time can rise.
