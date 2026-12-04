# Incident management — design

## Data model
`incidents` stores the current case: title, category, severity, status, selected building, simulated coordinates, creation/update timestamps, description and reporter label.

`incident_events` stores an append-only timeline of report creation and status changes. It references the incident with `ON DELETE CASCADE`.

## Request flow
1. The public report route validates form fields and inserts an incident.
2. The store layer inserts the matching `reported` event in the same SQLite transaction.
3. The incident detail route loads the case and its events.
4. The administrator status route checks the session role, validates the requested status, updates the case and appends a status event.
5. The map and dashboard derive active clusters and statistics from the incident records.

## Campus layout and monster emergence
The top-down SVG follows the user's final text layout (north/up): Training Ground at the top; the three amphitheatres grouped as one clickable building beneath it; Girls’ Dorms on the left; Boys’ Dorms 2 below the girls’ dorm; Bâtiment D to the right of Boys’ Dorms 2; Refectory below Boys’ Dorms 2; Boys’ Dorms 1 below the Refectory; Bâtiment C isolated in a detached far-eastern quarantine yard, beyond a marked Rift and reached by a narrow causeway; Main Amphi (Zlafa) with Library immediately to its right, positioned in the gap between the Refectory and Boys’ Dorms 1; larger Bâtiments A and B below; and Entry at the bottom center. Entry is a non-reportable landmark. The far-east yard is intentionally separated visually and spatially from the main campus with a broken-rift boundary, warning markers, fog, dead trees and strange lights. This is a relative schematic, not surveyed geometry.

When a building is selected, unresolved reports there are grouped by monster family. A shared visual-scale function increases monster size with both the family’s incident count and its average severity (1–3). The inspector separately displays exact counts, urgent cases, average/max severity, and the original incident categories. Resolved incidents do not contribute to the monster display.

## Spatial flow
1. Filter out resolved incidents.
2. Run DBSCAN on `(latitude, longitude)` points using Haversine metres.
3. Group non-noise points by cluster label.
4. Count monster families from the category mapping.
5. Assign the dominant monster when its share is at least 50%; otherwise assign Ghost.
6. Calculate zone priority as the sum of member incident priorities.

## Security and limits
The configured local administrator password is a hackathon convenience, not a full account system. Use environment variables for the password and session secret. Keep the server bound to localhost. The map follows the supplied sketch's relative layout; locations are simulated around building anchors and must not be represented as surveyed INPT coordinates.
