# INIT-0034: Applications export-sheets CLI

## Identifier
INIT-0034

## Title
Applications export-sheets CLI command (Google Sheets)

## Scope
Add `applications export-sheets` CLI command that exports enriched application
data to a Google Sheets worksheet.  Reuses the shared query/conversion logic
from the applications export pipeline.  Google Sheets client boundary is
`gspread` with service-account credentials resolved from environment variables.

## Status
in-progress

## Verification
- [ ] `python -m unittest tests.test_applications_export_sheets -v` — all pass
- [ ] `python -m unittest tests.test_applications_export -v` — all pass (regression)
- [ ] `python dev.py test` — full suite green
- [ ] `python dev.py validate` — validation green

## Follow-up
- PR review and CI pass required before merge.
