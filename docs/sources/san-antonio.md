# Source: San Antonio 311

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | City of San Antonio, Open Data SA (ArcGIS account `CoSAGIS_Opendata`) |
| Service | ArcGIS REST FeatureServer, `311_All_Service_Calls`, layer 0 |
| Page limit | 2,000 rows per call |
| Rows | 513,017, almost all from the last 13 months (506,360): the city keeps a rolling window. |
| Updated | Runs a few days behind. Newest request on the check date: 2026-11-27, so this city is called stale after 7 days, not 3. |
| License | The ArcGIS item carries the city's "as is" disclaimer and no named licence. Used with attribution as public open data. |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `CaseID` | |
| type | `TypeName` | 239 values in the window; 23 mapped into 16 services |
| created | `OpenedDateTime` | |
| due | `SLADate` | filled on every row |
| closed | `ClosedDateTime` | |
| status | `CaseStatus` | OPEN or CLOSED |
| area | `CouncilDistrict` | 10 districts; 17% of rows are filed under district 0, treated as no district |
| agency | `Department` | |

Never requested: `ObjectDescription`, `XCOORD`, `YCOORD`.

## Caveats found

- **No status-change column**, so every daily run re-reads the whole window (about 250 calls).
- **No outcome column.** The pages say the city does not publish what was done.
- The feed has its own `LateYesNo` flag. It is not used: the deadline share here is computed the same way as for every other city, from the due date and the close date.
- **Some requests close within the hour.** 31% of closed pothole requests and 33% of traffic signal ones close less than an hour after they are opened, and most of those types arrive by "web" rather than by phone. That may include crews logging work they found themselves. The feed has no column that tells the two apart, so they are counted like any other request; read San Antonio's fastest figures with that in mind. Checked again 2026-12-01: the only channel column, `SourceID`, says "web", "voice_in" or "Face to face". It does not settle it. Potholes by phone almost never close within the hour (7 of 3,122 from December 2025 to November 2026) while 44% of web ones do, which fits crews entering work through a web form, but traffic signal requests close within the hour 35 to 59% of the time whichever way they arrive. No column says who opened a request, so the cautions stay.
- Area is the council district only. Ten districts are too few for a "who waits longer" comparison.
- The city's 311 web page refused an automated request (HTTP 403) on the check date, so no link is listed, only the number.
