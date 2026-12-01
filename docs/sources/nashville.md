# Source: Nashville hubNashville (311)

Checked live 2026-12-01.

| | |
|---|---|
| Publisher | Metropolitan Government of Nashville and Davidson County, Nashville Open Data (ArcGIS account `NashvilleOpenData`) |
| Service | ArcGIS REST FeatureServer, `hubNashville_(311)_Service_Requests_1` (2017 to present), layer 0 |
| Page limit | 2,000 rows per call |
| Rows | 249,397 in 2026 to date. Only the last 400 days are read. |
| Updated | Daily. Newest request on the check date: 2026-12-01 |
| License | Governed by Metro's Open Data Executive Order, per the ArcGIS item |

## Fields used

| Ours | City column | Notes |
|---|---|---|
| id | `Request__` | |
| type | `Subrequest_Type` | 107 values; 15 mapped into 13 services |
| created | `Date_Time_Opened` | |
| closed | `Date_Time_Closed` | |
| status | `Status` | 18 values, all mapped |
| area | `Council_District` | 35 districts; about 30% of rows have none |

Never requested: `Address`, `City`, `ZIP`, `Latitude`, `Longitude`, `Contact_Type`, `Preferred_Language`.

## Caveats found

- **Nearly a third of rows are calls answered on the spot** ("Resolved by hubNashville on First Call") and another tenth are towing control numbers. Neither is a request waiting on a fix, and neither is mapped.
- **Open or closed follows the close date.** Closed, Canceled, Regret and Accept carry a close date on every row. "BATCH CLOSE" and "COMPLETE" read as closed but carry none, so those few requests are treated as last seen open.
- **Tree maintenance is left out.** 31% of its closed requests close within an hour of being opened and 68% within a day, which reads as a ticket being passed to a crew, not a tree being trimmed. Traffic lights and damaged signs also close fast (about half within a day) but that is plausible for those repairs, so they stay.
- **No status-change column**, so every daily run re-reads the whole window.
- **No due date and no outcome column.** The one thing a status says is "Canceled", counted as closed without the work.
- `Parent_Request` is empty on every row in the window, so duplicates cannot be set aside.
- No pothole or street light type appears among the mapped ones; those requests may sit under a type not yet identified. See the roadmap.
- Area is the Metro Council district. Thirty-five districts with no resident counts in the feed means no "who waits longer" comparison yet.
