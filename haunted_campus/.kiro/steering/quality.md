# Quality and UX steering

## Visual direction
Use a restrained haunted-institution atmosphere: deep plum/charcoal backgrounds, warm amber highlights, subtle borders, legible typography and restrained monster accents. Avoid clutter, childish styling and excessive animation.

## Accessibility
- Every form field has a visible label.
- Interactive map markers and buildings have accessible labels and useful titles.
- Use visible keyboard focus states and semantic headings/tables.
- Keep color from being the only indicator of severity or status.
- Respect reduced-motion preferences.

## Testing expectations
Run `python -m compileall -q .` and `python -m unittest discover -s tests -v` after changes. Add tests for database migrations, input validation, permission boundaries, event history, clustering edge cases and priority scoring. Flask route tests must run in an environment with `requirements.txt` installed, not be silently treated as passed when skipped.

## Scope control
Do not add a frontend framework, cloud services, user-uploaded files or a complex identity provider for the local hackathon demo. Clearly document approximations, synthetic data and demo-only security assumptions.
