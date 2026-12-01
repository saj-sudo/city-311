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

**Set aside.** Duplicates (counted, not timed). Information calls and city-initiated work (not covered). Rows with no id, no created date, or a close date before the created date (rejected and counted in `meta.json`).

**Suppression.** Any group under 30 requests shows no figure.

**Who waits longer (Baltimore).** Neighborhoods with 200 or more residents are ranked by a measure (share Black, share Hispanic or Latino, share of occupied homes rented; 2020 Census counts published by the city) and cut into thirds. Each third's requests are pooled and summarized as above, one service at a time. A difference is reported only when the outer thirds' median intervals do not overlap **and** the gap is at least 1 day **and** at least 20% of the wait.

## Limits

- **Closed is not fixed.** Nothing here verifies work on the street. For several Baltimore agencies and all of DC the record does not say what was done.
- **Reports are not need.** Who reports varies with income, education and race (Liu, Bhandaram and Garg 2023; Annals of Applied Statistics 2025). Reports per 1,000 residents describe reporting, not conditions.
- **Association only.** The equity comparison does not control for request volume, crew routing, housing age or anything else. It cannot say why a gap exists.
- **Thirds are coarse.** Baltimore neighborhoods are highly segregated; the top third by share of Black residents runs from 89% to 98%.
- **No income yet.** That needs the Census ACS API, which now requires a key.
- **Deadlines differ by city and service** and are set by the city. A generous deadline is easy to meet. Compare typical times, not only scores.
- **Cross-city comparison is not like for like.** Service definitions, statuses and deadlines differ. The site does not rank cities.
- **Type mapping is a judgment call.** Each service lists the city request types it includes, on its page and in `pipeline/cities/`.
- **Recent months move.** As slow requests close, a recent month's typical time can rise.
