# Incident management — implementation checklist

- [x] Persist report descriptions and reporter labels.
- [x] Allow new reports to use a user-selected point on the schematic map.
- [x] Add incident detail pages.
- [x] Record report and status events.
- [x] Add an administrator-only status workflow.
- [x] Protect POST forms with CSRF tokens.
- [x] Add workflow and spatial dashboard metrics.
- [x] Improve responsive styling and SVG map affordances.
- [x] Replace the earlier map with the 12 reportable locations and Entry landmark from the user’s final text layout.
- [x] Make selected locations reveal monster families scaled by report count and severity.
- [x] Show exact family counts, urgent cases and severity in the location inspector.
- [x] Add SQLite migration coverage and core unit tests.
- [ ] Replace schematic building geometry with verified INPT campus geometry.
- [ ] Replace simulated incident offsets with map-selected coordinates.
- [ ] Add verified campus accessibility / safety metadata if the institution approves it.
- [ ] Run the full Flask route suite on the judging machine after installing `requirements.txt`.

- [x] Group all three amphitheatres into one clickable incident location.
- [x] Add Girls’ Dorms and Bâtiment C; rename Main Amphi to Main Amphi (Zlafa).
- [x] Enlarge Bâtiments A and B and add Entry as a non-reportable landmark.
