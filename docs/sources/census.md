# City census

Which cities were looked at, and why each one is in or out. Checked live 2026-12-01 with
`scripts/probe_city.py`, which asks a portal only for metadata, counts and group-bys.

A city passes when all of these hold:

- the city itself publishes the feed, under terms that allow reuse;
- the newest request is days old, not months;
- at least 13 months of history;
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
| Oakland, CA | Socrata `quth-gb8e` | 116,141 | council district | no | no | **Out.** 18,510 requests are marked CANCEL with no date of any kind, and no column records when a status changed, so one request in six cannot be timed or set aside honestly. |
| Norfolk, VA | Socrata `nbyu-xjez` | not counted | none | no | no | **Out.** No area column and no close date. |
| Honolulu, HI | Socrata `jdy7-ftwe` | not counted | none | no | no | **Out.** No licence stated, no close date, and the only place column is the street. |
| Cambridge, MA | Socrata `2z9k-mv9g` | not counted | none | no | no | **Out.** The listed publisher is SeeClickFix, not the city, with no licence stated. |
| Baton Rouge, LA | Socrata `7ixm-mnvx` | not counted | none | no | no | **Out.** Rows last updated 2026-10-28, and no area column. |
| Gainesville, FL | Socrata `78uv-94ar` | not counted | | | | **Out.** Last updated July 2023. |
| Buffalo, NY; Memphis, TN; Chattanooga, TN | catalog search | | | | | **Not found** on the Socrata catalog. They may publish elsewhere; not yet looked for. |
| Detroit, MI | not probed | | | | | **Open question.** Its feed may originate from SeeClickFix; check it is the city's own publication first. |

## Platforms that cannot be used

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
| Cincinnati | Community Council Boundaries (CAGIS) | **not in use.** The catalog entry points at a CAGIS page, and the one ArcGIS service found by search could not be tied to the city or to CAGIS. Also, the 311 feed uses joint names such as "Hyde Park - Oakley" that no single outline matches. |
| Somerville | Wards (a zipped shapefile from 2017) | **not in use.** Reading it needs a shapefile and projection library this pipeline does not carry. |

Cities without outlines still have name search; the location and address lookups say they could
not place the point and ask for the name.
