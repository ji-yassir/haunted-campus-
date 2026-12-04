# Incident management — requirements

## User stories

### Student / visitor reporting
- As a student, I can submit an incident with a title, category, building and severity.
- As a student, I can optionally provide a description and reporter name.
- As a student, I can click the schematic campus map or enter map coordinates to pin the report location.
- As a student or administrator, I can select TG, the combined Amphis 1–3 building, Girls’ Dorms, Boys’ Dorms 1 and 2, BD, Refectory, BC, Main Amphi (Zlafa), Library, BA, or BB to inspect that location.
- When a location is selected, its monster families emerge; their visual size reflects unresolved incident count and average severity, with exact values shown beside them.
- As a student, I receive a reference number and can open the incident case file.

### Administrator workflow
- As an administrator, I can enter administrator mode with a configured local demo password.
- As an administrator, I can change an incident to open, in progress or resolved.
- As an administrator, I can inspect the recorded activity history for a case.
- As a visitor, I cannot change incident status without administrator access.

### Operations overview
- As a campus operator, I can view totals by status, resolution rate, resolution time and active incident families.
- As a campus operator, I can inspect nearby unresolved incidents grouped into Haunted Zones.
- As a campus operator, I can filter the SVG map by building, monster family or cluster.
- As a campus operator, I can compare monster counts, urgent cases, and severity at the selected location.

## Acceptance criteria
- Invalid categories, buildings, severities and oversized text are rejected server-side.
- Every report and status transition creates an event record.
- A successful status change updates the incident's `updated` timestamp.
- Resolved incidents are excluded from active clustering.
- The spatial cluster reports a dominant monster only when one family represents at least half of the cluster; otherwise it is a Ghost.
- All forms include CSRF tokens.
- The app remains runnable locally without network access after dependencies are installed.
