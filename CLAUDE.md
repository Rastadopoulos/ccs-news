# CLAUDE.md — CCS Brief

## Brief generation workflow

When generating the brief, rewrite the single canonical digest file as one complete document. Do not create separate delta or partial files unless explicitly asked.

## CCS dashboard

Before changing anything the dashboard shows, read `dashboard/EDITORIAL_STYLE_GUIDE.md` and follow it.

- Change the generators (`scripts/dashboard_editorial.py`, `scripts/reliability_dashboard.py`, the map in
  `scripts/build_dashboard.py`) or the CSVs in `dashboard/data/curation/`. Never edit `dashboard/index.html` by hand.
- Reuse the labels, number formats and source functions in `scripts/dashboard_editorial.py`; do not write new ones elsewhere.
- Every published number needs its definition, unit, scope, reporting date and source. Blank means unknown, never zero.
- Keep design capacity apart from actual performance, and programme limits apart from awards and payments.
- Interpretation must be sourced and dated in the curated CSVs. Never generate it to fill a space.
- Update `dashboard/data/curation/NOTES.md` with any curated data change, and `revisions.csv` for a published correction.
- Run `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/ -q` before and after rebuilding. Do not weaken a test to pass.
- Do not overwrite files in `dashboard/snapshots/`, send emails or dispatch workflows unless asked.
