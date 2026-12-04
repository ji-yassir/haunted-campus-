# Architecture steering

## Stack
- Python and Flask for HTTP routes and server-rendered pages.
- SQLite for persistence and event history.
- Jinja templates with plain HTML/CSS. No browser-side JavaScript is required: Python generates SVG links for map selection and Flask processes the selected coordinates.
- Python DBSCAN with Haversine distance for spatial grouping.
- Server-rendered top-down SVG for the schematic INPT campus plan and selected-location monster bursts.

## Module boundaries
- `app.py`: application factory, routes, request validation, session role checks and template composition.
- `store.py`: schema, forward-compatible SQLite migration, persistence, seed data and event log.
- `cluster.py`: pure spatial clustering and priority calculations; no Flask or database dependency.
- `campus.py`: campus geometry and geographic conversion helpers.
- `monsters.py`: one authoritative mapping from operational categories to visual monster families.
- `mapsvg.py`: escaped server-side SVG generation, including 10-metre clickable report-pin cells; do not place database or route logic here.

## Engineering constraints
- Parameterize SQL values; never interpolate user input into SQL.
- Escape user-provided text in HTML/SVG output.
- Validate all submitted form values on the server.
- Protect POST requests with CSRF tokens and protect administrative status changes with an administrator session.
- Keep the default bind address on localhost. Do not present the demo password as production authentication.
- Preserve deterministic seed data for repeatable judging and tests.
- Prefer standard-library solutions unless a dependency provides clear value.
- Keep application behavior, validation, analytics, SVG generation and map interactions in Python. HTML/CSS are presentation only; do not add JavaScript for features that can be implemented as server-rendered links or forms.
