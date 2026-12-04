# Kiroween judging demo (3–4 minutes)

## 1. Start with the problem (20 seconds)

"Campus issues are usually reported through scattered messages. The Haunted Campus turns them into traceable incidents and makes recurring trouble spots visible. The monsters are just a memorable way to read the incident families."

## 2. Show the map and Haunted Zones (40 seconds)

Open the campus map. Point out the monster filters, incident dots and clustered Haunted Zones. Click a building to filter by area, then open a zone to show the reports contributing to that hotspot. Explain that the map is schematic and the demo incidents are synthetic.

## 3. Submit a new report (40 seconds)

Report a problem with a title, category, building and severity. Add a short description and reporter name. Click an empty spot on the map to set the location pin, then submit. Open the resulting incident case file and show its report event.

## 4. Process the incident as an administrator (40 seconds)

Open **Admin login** and use the configured demo password (`haunted-demo` unless changed in the environment). Return to the incident and change its status to **In progress** or **Resolved**. Show that the event timeline records who performed the action and when.

## 5. Explain the technical contribution (50 seconds)

- Reports are stored in SQLite; Flask handles validation and routes.
- DBSCAN groups nearby unresolved incident coordinates using Haversine distance in metres.
- The cluster's dominant incident family determines its monster; a mixed cluster becomes a Ghost.
- The priority score is explainable: severity + capped age contribution − an adjustment when work is in progress.
- The dashboard exposes status totals, resolution rate, mean time to resolution and spatial hotspots.

## 6. Close honestly (20 seconds)

"This is a local hackathon prototype with synthetic data and a schematic INPT-inspired map. Before operational use, the campus geometry and coordinates must be verified, and the demo login must be replaced with the institution's identity system."
