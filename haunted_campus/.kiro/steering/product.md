# Product steering — The Haunted Campus

## Product goal
Build a useful, local-first campus maintenance and incident-response tool whose horror theme makes incident patterns memorable without obscuring the operational workflow.

## Users
- **Student / visitor:** submits a clear incident report and can inspect its case file.
- **Campus administrator:** reviews the operational queue and changes incident statuses.
- **Hackathon judge:** should understand the workflow and spatial-analysis value within a short live demo.

## Product principles
1. Real incident categories and severity remain the source of truth; monsters are presentation only.
2. Keep reporting fast: title, category, building and severity are required; description and reporter name are optional.
3. Make every status change explainable through the incident activity timeline.
4. Highlight actionable spatial patterns rather than clustering for decoration.
5. Preserve local execution and a small dependency footprint. No React, cloud service, map API or external frontend CDN.
6. Use the user’s final relative INPT layout: TG; one grouped Amphis 1–3 location; Girls’ Dorms; Boys’ Dorms 2; BD; Refectory; Boys’ Dorms 1; BC pushed to the far-right campus edge; Main Amphi (Zlafa) with Library attached to its right and centered in the gap between Refectory and Boys’ Dorm 1; larger BA and BB; and Entry at bottom center. Entry is a non-reportable landmark. Keep the map labelled schematic until surveyed coordinates are available.
7. Monster visuals are a severity-and-volume encoding: more unresolved incidents and higher average severity produce larger, more prominent monsters. Exact operational counts and severity remain visible in the location inspector.

## Demo success criteria
A judge can report an issue, open its case file, sign in as an administrator, update its status, see the event history, and identify a Haunted Zone from the campus map and dashboard.
