# Roadmap

Rewritten 2026-12-01 after the second build-out, updated the same day after a third and a fourth batch of cities, and on 2026-12-07 after a reliability pass. The first version of this file planned NYC next; that changed (see "Why not NYC yet").

## What exists

Nineteen cities: Austin, Baltimore, Buffalo, Chicago, Cincinnati, Cleveland, Dallas, Detroit, Kansas City (MO), Long Beach (CA), Nashville, New Orleans, New York City, Pittsburgh, Sacramento, San Antonio, San Francisco, Somerville (MA), Washington DC. A Python pipeline with four readers (ArcGIS, Socrata, CKAN, OpenDataSoft), a bilingual static site, an equity page for Baltimore, and a join to Funding Atlas.

Shipped in the second build-out:

- **Four cities** chosen for publishing raw 311 data without giving residents a readable account of it. The census of candidates, with a reason for every rejection, is `docs/sources/census.md`.
- **Find your part of town**: name search, on-device location, and an address lookup through the Census geocoder.
- **How to report**, on every city, area and service page, from each city's own 311 page.
- **Graphics**: "of every 10 requests, how many are done", a stepped month-by-month chart with the deadline drawn on it, a locator map on area pages, a year-long sparkline per service, a named district map for cities with few areas.
- **Money the city could apply for**, from Funding Atlas, on service pages in Maryland, Missouri and Louisiana.
- **Refresh**: one city failing no longer holds back the others.
- **Checks**: privacy test over every city file, recorded fixtures per city, `astro check` and a find-your-area browser test in CI, the accessibility sweep reads its page list from the data.

Shipped in the third batch:

- **Cleveland, San Antonio, Dallas and Nashville.** Cleveland has neighborhoods and deadlines; San Antonio and Dallas have deadlines; Dallas also records outcomes. All four have maps.
- **Louisville, Miami and Denver were probed and left out**, Louisville only after a full read showed its close dates are not repair dates. Reasons are in `docs/sources/census.md`.
- **The probe script reads ArcGIS layers** as well as Socrata datasets.
- **One working database and one refresh job per city**, so a lost cache or a failed feed costs one city.

Shipped in the fourth batch:

- **Detroit, Pittsburgh, Chicago and New York City.** Pittsburgh needed a CKAN reader. Chicago and New York are read a week at a time on first fetch, and only the departments that fix things are downloaded.
- **Cautions on the page.** A city file can attach a note to a service or a city; it prints beside the figure and keeps that figure off the home page and out of the city map. Eight services and one city carry one.
- **Backlog age, slower or faster than a year ago, and a by-department table**, for every city.
- **Chicago has a "who waits longer" view**, from the city's own census table by community area.
- **Houston, Boston, Philadelphia, Sacramento and Minneapolis were probed and left out**; reasons are in the census.

Shipped after that:

- **New York's outcomes.** The agencies' closing sentences are read and mapped by hand (115 phrases, 99.8% of closures). Duplicates and promises of later work are no longer counted as closures.
- **Chicago leaves out the city's own entries**: bulk "Mass Entry" and "Generated In House" rows, and requests opened by the department that does the work. Its two fast-close cautions are gone.
- **Buffalo**, by planning neighborhood, with the city's own outlines. Potholes and illegal dumping carry a fast-close caution; street paving is left out.
- **Sacramento**, by council district. Calls about places outside city limits are not read; parking (no close dates) and the catch-all types are left out; illegal dumping carries a caution.
- **Long Beach**, by council district, through a new OpenDataSoft reader (and probe support). E-scooter hand-offs are left out; four repair services carry a fast-close caution.
- **Publishing to GitHub Pages**, built inside the daily refresh, with every link working under a project sub-folder. `vercel.json` is gone.
- **A map for Cincinnati**, from CAGIS's community council layer, which draws the joint councils the feed uses.
- **A one-page report card** for every neighborhood, ward and district, at `/<city>/<area>/card/`, laid out to print.
- **New York's heat and hot water**, from the housing department's closing sentences (23 phrases, all read). It carries a caution: the landlord restores heat, and the wait is until the department closed the complaint.
- **A caution by rule where most requests are handed on.** More than half of a service's requests transferred, citywide or in an area, and the page says so without anyone writing a note. It caught Baltimore's illegal dumping (59%) and New Orleans's property condition (73%). A written note still wins; a run prints which services trip the rule.
- **What changed this month**, at `/<city>/changes/` and `/<city>/<area>/changes/`, each with an Atom feed (`feed.xml`). Three full months against the same three a year earlier, and moves in the backlog over 90 days. The feed history lives in `site/data/<city>/changes.json`.
- **Year-on-year was silently empty for eight cities**: a 400-day history cannot hold "the same month a year ago" when that month starts up to 425 days back. Every Socrata and CKAN city now reads 500 days.

Shipped 2026-12-07:

- **A refresh that survives busy servers.** The daily refresh had failed every day since it reached `main`. New York's portal sheds load (about one call in three gets an instant 503), four quick tries were not enough over a 20-minute first read, and the job's cache was saved only on success, so New York restarted from nothing each day. Now: one retry policy for every reader (`net.py`: seven tries, waits up to 90 seconds, Retry-After honoured, no retry on a 400 or a refusal); a first read taken a week at a time resumes where it stopped; the database is saved even when a job stops part way; a city whose server is busy today is a warning, and the run fails only when a city is behind longer than its file allows or `verify.py` disagrees with the city.
- **Outlines and census tables are read weekly**, and a failed read keeps the copy held. Long Beach's outline layer (429) and Chicago's census table (503) each failed a whole city this week.
- **The site says whose fault old figures are.** If our own read has not worked for two days, the banner says so instead of suggesting the city's feed stalled.
- **Somerville has a map**, from the city's zipped 2017 ward shapefile, through a small pure-Python reader (`shapefile.py`, Lambert conic inverse). Every city now has outlines, so the planned bounding box is not needed. A spot inside a city's box but in none of its areas (a park, a river, the next town) is told "in or near" that city.
- **Lighthouse and a print check in CI.** Floors on six pages; every city's busiest report card must print on one Letter page.
- **Austin**, by council district, without its street services (potholes, sidewalks and traffic signals close the same day too often). **San Francisco**, by analysis neighborhood, with only the services that fix or clean something.
- **Boston rechecked**: its old system stopped in November 2026, but the new one has a full year only from about July 2027. **Charlotte, Rochester, San Jose, Los Angeles, Tulsa and Cape Coral** probed and left out; seven more cities have no 311 feed listed. Reasons are in the census.

## Known gaps

- **New York covers five agencies and heat and hot water.** Noise and parking (the bulk of its 311 volume) are left out on purpose: they are police responses that close within a day, not repairs.
- **What Chicago's and New York's own tools show is not established.** Their sites could not be read from the build environment, so nothing here claims to fill a gap in them. A person needs to look.
- **Fast closes that may be crew-logged** remain flagged in San Antonio only: its one channel column (web or phone) does not settle it. Chicago's are settled: the feed says who opened each request, and the city's own entries are left out.

- **Buffalo's own 311 page refused an automated check**, so no contact details are listed and whether it shows wait times is unconfirmed. Memphis has no feed, Chattanooga publishes only a whole-file CSV, Minneapolis has no area column and is seven weeks behind. Boston's portal was down on the check date.
- **Nashville has no pothole or street light service.** No request type with those names is mapped; they may sit under a type not yet identified.
- **San Antonio's fastest figures may include crew-logged work** (see its source note). Its `SourceID` column says only web or phone, which does not tell them apart.
- **Detroit and Pittsburgh list no phone number or link**: Detroit's reporting page refused an automated check and Pittsburgh's was not found.
- **Somerville's ward outlines are from 2017.** Whether the wards were redrawn after the 2020 Census has not been checked.
- **Kansas City's 311 link** could not be checked by machine (its site answered 403). **San Antonio and Somerville** list only "311".
- **Funding** shows for Baltimore, Kansas City and New Orleans only, and four kinds of work. Ohio and DC have no Funding Atlas file; Massachusetts had no matching open program; Texas and Tennessee produced no funding section either, and the reason has not been checked.
- **The refresh has never published the site**: GitHub Pages is not switched on (see "Needs a person").
- **Spanish strings added in this build-out have not had a fluent review.**

## Next, in order

1. **Watch the first refresh after this branch reaches `main`.** New York may take two or three days to finish its first read in CI now that it resumes; it should show as a warning, not a failure, until then.
2. **Boston, around July 2027**, when its new system holds a full year. Or sooner, if mapping its old request types onto the new ones is judged worth it.
3. **Income in the equity view** (ACS 5-year, block-group population centroids, pure Python). Needs a Census API key.
4. **Tree cover against tree requests**, once livability-map publishes its hex layers. Nothing from that project is usable yet.
5. **Look again for big-city feeds that moved**: Los Angeles's MyLA311 data was not found on either portal.

## Why not NYC yet

NYC has several 311 tools already and about three million rows a year. The cities added instead have feeds and no public account of them. The Socrata reader NYC needs now exists; what is left is an app token, a community-district area mapping and a decision on whether its free-text resolution field can be mapped.

## Decided against

- **Cross-city rankings.** "Closed" means different things in different cities, and half have no deadline.
- **SeeClickFix and Open311 cities.** One refuses automated requests; the other cannot be asked to leave out addresses and coordinates.
- **Oakland.** One request in six is cancelled with no date of any kind.
- **New York's noise and parking complaints.** Every closure is a police response within the day; nothing is repaired.
- **Louisville.** Its close date is the filing date on nearly every street, light, signal and sidewalk request.
- **Retrying a city web page that refused an automated request** under a different identity.
- **Using the portal's point-in-region columns or request coordinates to assign areas.** Only an area the city itself wrote on the request is used.

## Needs a person

- **Turn on GitHub Pages** (the daily `publish` step fails until this is done, and the site has never been public): Settings → Pages → Source: "GitHub Actions". Optionally set the repository variable `SITE_URL` (a custom domain; otherwise the site lives at `https://saj-sudo.github.io/city-311/`). The deploy runs from `main`, so it starts once this branch is merged.
- **A fluent Spanish review.**
- **January 2027**: Baltimore and DC publish one layer per year (the other eight cities do not). `pipeline/cities/baltimore.toml` and `dc.toml` need the 2027 layer added by hand (DC's layer ids are arbitrary).
- A Socrata app token as the `SOCRATA_APP_TOKEN` Actions secret (optional; the refresh works without it but is throttled sooner).
- Check by hand: San Francisco's 311 "reports and visualizations", Kansas City's 311 link, San Antonio's 311 web page, Somerville's outside-the-city number, Detroit's and Pittsburgh's reporting pages.
- Look at Chicago's and New York's own 311 tools and write down what they show, in `docs/sources/chicago.md` and `nyc.md`.
- Confirm Baltimore's data licence; resident conversations.
- Boston is still the best later addition once its move to a new system finishes (expected early 2027).

## Sizes, 2026-12-01

- `site/data`: 5.3 MB committed across fourteen cities. Baltimore's `areas.json` (1 MB) changes daily, and Chicago's and New York's are about half that; watch repository growth.
- Site: 3,925 pages (the report cards added about 1,500), built in about 16 seconds. The accessibility sweep makes 462 page checks.
- First full fetch: Chicago and New York are about 1.1 million rows each and took roughly 20 to 25 minutes read a week at a time. Baltimore is the same order. The rest are minutes.
