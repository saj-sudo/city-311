# City census

Which cities were looked at, and why each one is in or out. Checked live 2026-12-01 with
`scripts/probe_city.py`, which asks a portal only for metadata, counts and group-bys. It reads
Socrata datasets and, with `arcgis <layer URL>`, ArcGIS layers.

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
| Boston, MA | CKAN, "311 Service Requests - NEW SYSTEM" | 99,986 since August 2025 | neighborhood | yes, with an on-time flag | closure reason | **Not yet.** The city is moving between two systems and requests are split across them, so either feed alone undercounts. Best candidate once the move finishes. |
| Philadelphia, PA | Carto `public_cases_fc` | not counted | none (zip code and coordinates only) | yes | no | **Out.** No area the city assigned. |
| Sacramento, CA | ArcGIS `Publisher_SacCity` | | | | | **Not found.** The published layers stop in 2020. |
| Minneapolis, MN | | | | | | **Not found.** |
| Buffalo, NY; Memphis, TN; Chattanooga, TN | catalog search | | | | | **Not found** on the Socrata catalog. They may publish elsewhere; not yet looked for. |
| Detroit, MI | not probed | | | | | **Open question.** Its feed may originate from SeeClickFix; check it is the city's own publication first. |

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
| Cincinnati | Community Council Boundaries (CAGIS) | **not in use.** The catalog entry points at a CAGIS page, and the one ArcGIS service found by search could not be tied to the city or to CAGIS. Also, the 311 feed uses joint names such as "Hyde Park - Oakley" that no single outline matches. |
| Somerville | Wards (a zipped shapefile from 2017) | **not in use.** Reading it needs a shapefile and projection library this pipeline does not carry. |

Cities without outlines still have name search; the location and address lookups say they could
not place the point and ask for the name.
