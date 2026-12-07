# City census

Which cities were looked at, and why each one is in or out. Checked live 2026-12-01 with
`scripts/probe_city.py`, which asks a portal only for metadata, counts and group-bys. It reads
Socrata datasets and, with `arcgis <layer URL>` or `opendatasoft <dataset API URL>`, ArcGIS layers and OpenDataSoft datasets.

A city passes when all of these hold:

- the city itself publishes the feed, under terms that allow reuse;
- the newest request is days old, not months;
- at least 13 months of history (the pipeline keeps 500 days, so three months can be compared with the same three a year earlier);
- request number, type, created date and status are filled, and there is a way to time a closure;
- every request carries an area the city assigned (neighborhood, ward or council district), so no
  address or coordinate has to be downloaded;
- the city does not already give residents a readable account of how long each service takes.

A due date and an outcome column are recorded but not required. Without a due date a city's pages
show the wait and no deadline score.

| City | Portal and dataset | Rows, 13 months | Area | Due date | Outcome | Result |
|---|---|---|---|---|---|---|
| Cincinnati, OH | Socrata `gcej-gmiw` | 177,598 | community council neighborhood (71) | yes, every row | no | **In** |
| Kansas City, MO | Socrata `d4px-6rwg` | 168,199 | council district (6) | no | cancelled only | **In** |
| New Orleans, LA | Socrata `2jgv-pqrq` | 102,699 | council district (5) | no | yes (39 values) | **In** |
| Somerville, MA | Socrata `4pyi-uqq6` | 139,640 (59,605 service requests) | ward (7) | no | no | **In** |
| Cleveland, OH | ArcGIS `opendataCLE` `Data_311` | 95,184 | neighborhood (34) | yes, 98% of rows | no | **In** |
| San Antonio, TX | ArcGIS `CoSAGIS_Opendata` `311_All_Service_Calls` | 506,360 | council district (10) | yes, every row | no | **In** |
| Dallas, TX | Socrata `d7e7-envw` | 458,807 | council district (14) | yes, 73% of rows | yes (49 values) | **In** |
| Louisville, KY | ArcGIS `LouisvilleMetro`, one layer per year | 175,303 in 2026 | council district (26) | no | no | **Out, after a full read.** The close date equals the filing date on 99% of closed street requests (38,967 of 39,493) and on essentially all closed street light, traffic signal and sidewalk requests. That is a ticket being passed on, not a repair, so a "fix time" from this feed would be false. Dates also carry no time of day, and the types are very broad ("Streets", "Trees"). |
| Nashville, TN | ArcGIS `NashvilleOpenData` `hubNashville_(311)_Service_Requests_1` | 249,397 in 2026 | council district (35) | no | cancelled only | **In** |
| Detroit, MI | ArcGIS `improve_detroit` (City of Detroit organisation) | 98,526 | neighborhood (205) | no | "Archived" only | **In** |
| Pittsburgh, PA | CKAN (WPRDC) resource `5202679a…` | 107,559 | neighborhood (90) | no | no | **In** |
| Chicago, IL | Socrata `v6vf-nfxy` | 2,265,450 (under half are requests for a fix) | community area (77) | no | cancelled only | **In** |
| New York, NY | Socrata `erm2-nwe9` | about 3.7 million a year (five agencies read, plus heat and hot water) | community district (59) | on almost no rows | yes, from the agencies' closing sentences | **In**, waits and outcomes. Heat and hot water added after the close-date check: 12% close the same day and 47% of closures say heat was restored. Noise and parking left out: 99.5% close within a day on a police response, nothing is repaired. |
| Oakland, CA | Socrata `quth-gb8e` | 116,141 | council district | no | no | **Out.** 18,510 requests are marked CANCEL with no date of any kind, and no column records when a status changed, so one request in six cannot be timed or set aside honestly. |
| Norfolk, VA | Socrata `nbyu-xjez` | not counted | none | no | no | **Out.** No area column and no close date. |
| Honolulu, HI | Socrata `jdy7-ftwe` | not counted | none | no | no | **Out.** No licence stated, no close date, and the only place column is the street. |
| Cambridge, MA | Socrata `2z9k-mv9g` | not counted | none | no | no | **Out.** The listed publisher is SeeClickFix, not the city, with no licence stated. |
| Baton Rouge, LA | Socrata `7ixm-mnvx` | not counted | none | no | no | **Out.** Rows last updated 2026-10-28, and no area column. |
| Gainesville, FL | Socrata `78uv-94ar` | not counted | | | | **Out.** Last updated July 2023. |
| Miami, FL | ArcGIS `CityMiamiFL`, "311 Service Requests Since 2015" | 0 | district | goal in days | | **Out.** The newest request is from 2024-08-10; the feed has stopped. |
| Denver, CO | ArcGIS `ODC_service_requests_311`, layer 53 | 395,222 | council district on 32% of rows; neighborhood column empty | no | in the status | **Out.** Two thirds of rows have no area, most rows are questions answered or handed to another agency, and the newest request was ten days old. |
| Berkeley, CA | Socrata `p88g-6gs2` | not counted | none | no | no | **Out.** No area column and no licence stated. |
| Seattle, WA | Socrata `5ngg-rpne` | not counted | council district | no | no | **Out.** No close date. |
| Montgomery County, MD | Socrata `5diu-yj9e` | not counted | none | no | no | **Out.** No area column, no close date, no licence stated. |
| Prince George's County, MD | Socrata `8nyi-qgn7` | not counted | none | no | no | **Out.** No close date; last updated 2026-11-17. |
| Baton Rouge, LA (ArcGIS copy) | ArcGIS `EBRGIS` | not counted | none | no | no | **Out.** Same gap as its Socrata copy: no area column. |
| Houston, TX | City ArcGIS server, `HOUSTON311_RECENT_SR_SNOW` | 40,981 | council district, super neighborhood | yes | no | **Out.** The only live layer holds a subset: about 41,000 requests in 13 months for a city of 2.3 million. An archive layer exists but is not current. |
| Boston, MA | CKAN, "311 Service Requests - NEW SYSTEM" (`254adca6…`) and the old system's yearly files, data.boston.gov (City of Boston; PDDL) | new system: 19,528 in November 2026, about 15,000 to 19,500 a month since July 2026 | neighborhood, council district, ward | yes, with an on-time flag | closure reason | **Not yet (rechecked 2026-12-07).** The move is nearly done: the old system took 368 requests in November 2026 and none in December. But the new system has carried full volume only since about July 2026, and its request types and columns differ from the old system's, so a year of comparable history on one system arrives around July 2027. Reading both would mean mapping two sets of request types onto one, and year-on-year would compare one system with the other. |
| Philadelphia, PA | Carto `public_cases_fc` | not counted | none (zip code and coordinates only) | yes | no | **Out.** No area the city assigned. |
| Buffalo, NY | Socrata `3tj7-3tdz` on `data.buffalony.gov` (City of Buffalo, Division of Citizen Services; public domain). The older `whkc-e5vr` stopped in May 2024. | 92,548 | planning neighborhood (35), 99.5% of rows | no | no | **In** (2026-12-01). Close-date check passed (sidewalks 1%, trees 2% same day); street paving left out (54% same day); potholes and illegal dumping carry a caution. The city's 311 page answered 403, so whether it already shows waits is on the hand-check list; the portal has no such page. |
| Sacramento, CA | ArcGIS `SalesForce311_View`, layer 0 (owner `Applications_SacCity`, listed on data.cityofsacramento.org) | 662,253, of which 19% outside city limits and not read | council district (8) | no | no | **In** (2026-12-01). Licence: the city's Open Data Terms of Use cover data on its portal. Close-date check passed (potholes 1%, sidewalks 5% same day). Catch-alls and parking (no close dates) left out; illegal dumping carries a caution. The city's 311 page and auditor dashboards show no waits by service. |
| Austin, TX | Socrata `xwdj-i9he` on datahub.austintexas.gov (City of Austin; public domain) | 290,953 | council district on 97% | no | duplicates in the status | **Held (2026-12-02).** The close-date check raises doubts for street services: sidewalk repairs close within a day 53% of the time, potholes 82%, and traffic signal requests close within the hour about half the time, whichever way they arrive (phone, web, or the "Spot311 Interface"). A sidewalk cannot be repaired in a day, so "closed" likely means inspected or put on a work list. Not Louisville's 99%, but the same kind of doubt; waiting on a decision. The city's 311 story page shows volumes only, no waits. |
| San Francisco, CA | Socrata `vw6y-z8j6` on data.sf.gov (SF 311; ODC-PDDL) | 940,548 | supervisor district and analysis neighborhood, 99% | no | no (`status_notes` is free text, never requested) | **Held (2026-12-02).** The Controller's Streets, Parks and Libraries Scorecard already publishes, citywide, the share of cleaning requests answered within 48 hours, graffiti removed within 48 hours and potholes answered within 72 hours. Three services and no neighborhoods, so this site would add a lot, but it is the "already a readable account" test; waiting on a decision. |
| Long Beach, CA | OpenDataSoft `service-requests` on data.longbeach.gov (City of Long Beach; CC BY) | 77,102 | council district (9) on every row | no | duplicates and cancellations in the status | **In** (2026-12-02). E-scooter reports (all handed to the operators) left out. Close-date check passed (sidewalks 20%, street repair 16% the same day); four repair services carry a fast-close caution. The Go Long Beach page shows no waits. |
| Minneapolis, MN | ArcGIS, one layer per year (`Public_311_2026`), City of Minneapolis, copyright waived | 81,290 in 2026 | none (coordinates only) | no | no | **Out.** No area column, and the newest request is from 2026-10-12. |
| Memphis, TN | ArcGIS Hub `data.memphistn.gov` (City of Memphis) | | | | | **Not found.** The city's hub lists 41 datasets and no 311 feed; the only "Requests" layer is a five-row test form. Checked 2026-12-01. |
| Chattanooga, TN | ArcGIS Hub `data.chattanooga.gov` (chattadata.org now redirects there), CSV item `7cdb7e4e7bfd45ed81098ebb8a45f5c9`, "311 Service Requests" (GOGov) | not counted | probably council district (the city's litter-only layer has one) | ? | ? | **Out for now.** Published only as a whole-file CSV with no query service and no licence, so columns cannot be chosen and the file likely carries coordinates. Not downloaded. Revisit if the city publishes a queryable layer. |
| Detroit, MI | not probed | | | | | **Open question.** Its feed may originate from SeeClickFix; check it is the city's own publication first. |
| Charlotte, NC | ArcGIS, the city's own `ODP/ServiceRequests311` layer on gis.charlottenc.gov | not counted | council district, neighborhood profile area | no | no | **Out (2026-12-07).** No status and no close date: a request cannot be timed. |
| Rochester, NY | ArcGIS `311_Case_Data` (owner `Open_Data_Admin`) | not counted | none (street and zip code only) | no | no | **Out (2026-12-07).** No status, no close date, no area. |
| San Jose, CA | CKAN, one resource per year, data.sanjoseca.gov (City of San Jose; CC0) | not counted | none (coordinates only) | no | no | **Out (2026-12-07).** No area the city assigned, and no close date (only "Date Last Updated"). |
| Los Angeles, CA | Socrata `data.lacity.org` lists only a 2013-2014 archive; ArcGIS `MyLA311_Cases` (owner `emdgisuser_lahub`) | 947 | council district, neighborhood council | no | action taken | **Not found (2026-12-07).** The only live layer is an emergency-management snapshot of three days of storm requests. The city's full MyLA311 feed was not found on either portal. |
| Tulsa, OK | ArcGIS `CustomerCare/Verint_Cases`, through a `utility.arcgis.com` proxy owned by `CityofTulsaGIS` | 34,130 | none documented | on 43% of rows | closure reason | **Out (2026-12-07).** No area column is named: ten fields are called only `userdefined_string_1` to `_10`, and finding out what they hold would mean downloading them. No licence stated, and the layer is not listed in a city data catalogue. Grouped counts are refused. |
| Cape Coral, FL | ArcGIS `OD_311_Issues` (owner `CapeCoral_CapeGIS`) | not counted | none | yes | no | **Out (2026-12-07).** No area column. The layer also publishes residents' names and addresses, which this project never requests. |
| Columbus, OH; Fort Worth, TX; Raleigh, NC; Indianapolis, IN; Oklahoma City, OK; Phoenix, AZ; Milwaukee, WI | city hubs and CKAN portals searched for "311" | | | | | **Not found (2026-12-07).** No 311 request feed is listed (Indianapolis's and Oklahoma City's hub addresses answered 404). |

## Platforms that cannot be used

- **City web pages that refuse an automated request** (San Antonio's, Louisville's and Kansas City's 311 pages answered 403). Not retried with a different identity; those cities list only what could be seen, and the rest is on the hand-check list in the roadmap.
- **SeeClickFix.** Its API answered a plain request with HTTP 403. Treated as a refusal; not worked around.
- **Open311 GeoReport v2** (Bloomington, IN and others). The standard has no way to ask for some
  columns and not others, so every response carries the address, coordinates and description of each
  request. That breaks the rule that those are never downloaded.

## Boundaries

Area outlines (for the maps and for "which area am I in?") come from each city's own boundary layer.

| City | Layer | Status |
|---|---|---|
| Baltimore | Neighborhood Statistical Areas (ArcGIS) | in use since V1 |
| Washington, DC | Wards from 2022 (ArcGIS, layer 53) | in use |
| Kansas City | City Council Districts effective 2023 (Socrata `5qar-bf4m`) | in use |
| New Orleans | City Council Districts (Socrata `d49t-wy6p`) | in use |
| Cleveland | Neighborhood Profiles (ArcGIS, same account as the 311 feed; 2024 rows) | in use |
| San Antonio | Redistricted Council Districts 2022 (ArcGIS, same account) | in use |
| Dallas | Council Districts (Socrata `vda9-h28y`) | in use |
| Nashville | Council Districts (Current) (ArcGIS, same account) | in use |
| Detroit | Current City of Detroit Neighborhoods (ArcGIS, same organisation) | in use |
| Chicago | Boundaries - Community Areas (Socrata `igwz-8jzy`) | in use |
| New York | Community Districts (Socrata `5crt-au7u`) | in use |
| Pittsburgh | Neighborhoods (CKAN, WPRDC, published by the City of Pittsburgh) | in use |
| Cincinnati | Community Council Boundaries, on CAGIS's own server (`cagisonline.hamilton-co.org`, Cincinnati folder, `CommunityCouncilEdits` layer 0) | in use from 2026-12-01. CAGIS is run by the city with Hamilton County. The layer draws the joint councils ("Hyde Park - Oakley", "CUF - Heights") as single areas, so all 70 feed names match; one needs an alias for a capital letter. East End is three pieces, joined. "CUF - Mount Auburn" has an outline and no requests. The service name says "Edits"; if it turns out to be a working copy, ask CAGIS for the published one. |
| Buffalo | Neighborhood Boundaries on the city's own GIS server (`gis.buffalony.gov`, `BaseFiles/Neighborhood_Boundaries`) | in use. All 35 names match the feed. |
| Sacramento | Council Districts (`Publisher_SacCity`, the city's own layer) | in use. |
| Long Beach | Council Districts (`arcgis_clb`, the city's own layer) | in use. |
| Somerville | Wards (a zipped shapefile from 2017, `ym5n-phxd`, public domain) | in use from 2026-12-07, read by a small pure-Python shapefile reader (`shapefile.py`). All 7 wards match the feed. |

Every city has outlines since 2026-12-07. A point inside a city's outline box but in none of its
areas (a park, a river, a neighbouring town) is told it is "in or near" that city and asked for the name.
