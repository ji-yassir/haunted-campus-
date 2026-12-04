## Forgotten Wing map expansion
- Moved Bâtiment C to the far-eastern edge, leaving a wide empty separation from the Library and main campus.
- Gave Bâtiment C a detached quarantine yard with a broken glowing Rift and a single narrow causeway.
- Expanded the SVG canvas and added haunted terrain contours, fog, dead trees, warning marks and strange lights while preserving Python-generated SVG interactions.
- Added regression tests for the isolated placement and decorative map features.

## Campus positioning refinement
- Moved Main Amphi (Zlafa) and the attached Library upward into the vertical gap between the Refectory and Boys’ Dorms 1.
- Shifted Bâtiment C to the far-right edge of the campus drawing while preserving its dimensions.
- Expanded the campus drawing width slightly and added regression checks for the new alignment and right-edge placement.

# Changelog

## Hackathon polish pass

- Reworked the interface into a responsive dark-campus operations dashboard.
- Added incident descriptions, reporter labels, detail pages and status-event history.
- Added local administrator mode, CSRF checks and server-side permission enforcement for status changes.
- Added clickable report-location selection on the schematic SVG map with coordinate validation.
- Expanded dashboard metrics and Haunted Zone summaries.
- Added SQLite migrations for existing v1 databases.
- Improved DBSCAN input validation and zone metadata.
- Added Kiro steering files, an incident-management spec and a judging demo script.
- Expanded tests for migrations, seed data, event history, clustering and web workflows.

## INPT layout and monster emergence pass

- Replaced the generic fictional building layout with the nine locations from the supplied INPT sketch.
- Kept the boys’ dormitories separate; Dorm 2 is positioned behind Dorm 1 and the refectory is positioned below Dorm 1.
- Reworked the campus graphic as a top-down responsive schematic with clickable locations.
- Selecting a location makes its active monster families pop out; monster size reflects both incident count and average severity.
- Added a location inspector with exact incident counts, urgent cases, average/max severity and underlying issue categories.
- Updated map pin placement to use the new top-down coordinate transform and refreshed the Kiro steering/spec documentation.

## Verification note

Core/database tests and template parsing pass in the packaging environment. Flask is not installed in that environment and network access prevented installing it, so the Flask route tests are included but were skipped here. Run the full suite after `pip install -r requirements.txt` on the judging machine.


## Final INPT layout correction
- Replaced the earlier guessed map arrangement with the user's final text layout.
- Added Girls' Dorms, Bâtiment C, and the Main Amphi (Zlafa) / Library pair.
- Combined the three amphitheatres into one reportable building, with three visible internal sections.
- Enlarged Bâtiments A and B and added Entry as a non-reportable map landmark.
- Updated synthetic incident hotspots, map transforms, tests, and Kiro specifications.


## Python-first interaction update

- Removed the browser-side JavaScript used for map pin placement.
- Added a Python-generated 10-metre SVG link grid; selecting an empty map cell sends coordinates to Flask and redraws the report pin server-side.
- Kept building, incident and Haunted Zone links above the pin grid so existing map navigation remains intact.
- Added tests for server-generated pin cells and report-pin rendering.
- HTML/CSS remain as presentation layers; business logic, validation, analytics and map interaction are handled by Python.
