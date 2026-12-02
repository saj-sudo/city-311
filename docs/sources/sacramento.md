# Source: Sacramento 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of Sacramento (owner `Applications_SacCity`), listed on the city's open data portal, data.cityofsacramento.org |
| Service | ArcGIS layer `SalesForce311_View/FeatureServer/0`, "Sacramento 311 Calls View (Current)", item `5b9a9448663f41b1898643b6d91201c4` |
| Rows | 1,666,133 since 2020; 662,253 in the 13 months before the check, of which 19% are outside city limits and not read |
| Updated | Real time |
| License | The item states none of its own. The city's Open Data Terms of Use grant any user access to and use of data offered through data.cityofsacramento.org, derivative works included, "as is"; the layer is listed there, and its sibling 311 layers name the same terms. |

An earlier census row said Sacramento's layers stop in 2020. Those were the `Publisher_SacCity` archive layers; this live one was not found then.

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `ReferenceNumber` | |
| type | `CategoryName` | 301 values; 16 mapped into 15 services |
| created | `DateCreated` | with a time of day |
| closed | `DateClosed` | |
| status | `PublicStatus` | CLOSED, NEW, IN PROGRESS (and "Closed" on a dozen old rows) |
| status_date | `DateUpdated` | lets the daily run read only what changed |
| area | `CouncilDistrictNumber` | "District 1" to "District 8"; rows reading "Non City" are not downloaded |

Never requested: `Address`, `CrossStreet`, `ZIP`, `Neighborhood` (filled on only 78% of rows), `SFTicketID`, `GlobalID`.

## Caveats found

- **Outside the city is left out entirely.** 128,190 calls in 13 months were about places outside city limits ("Non City"). They are not the city's work, so they are not read, not even for citywide figures.
- **The close-date check passed.** Of requests filed December 2025 to November 2026, the share closed the same day: potholes 1%, street repair 2%, street lights 2%, sidewalks 5%. Tree inspections 22%, which fits an inspection.
- **Illegal dumping closes fast.** 26% close within the hour (37% the same day), with nothing to say who opened them. It carries a caution.
- **Parking enforcement is left out.** 98% of closed parking requests have no close date, so they cannot be timed.
- **Catch-alls are left out.** "Streets General" and "Urban Forestry General" close the same day 96 to 97% of the time; information calls, hand-offs and the many homeless camp types are a different kind of request from a repair.
- **About 1% of rows close before they were filed** (6,897 of 683,834 read) and are rejected, as for every city. With those set aside, five districts' missed-collection counts matched the city's exactly.
- **One missed-collection type covers garbage, recycling and yard waste**, so the service is labelled that way.
- No due date and no outcome. The pages show the wait and no deadline score.

## What the city's own tools show

The 311 Service Center page (cityofsacramento.gov/information-technology/311) gives the number, the outside-city number and an email response time; it shows no wait times by service. The City Auditor's dashboards cover audit follow-up, staff diversity and the whistleblower line, not 311. Both read on the check date.
