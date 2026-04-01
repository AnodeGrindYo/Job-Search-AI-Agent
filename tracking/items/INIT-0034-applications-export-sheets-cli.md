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
done

## Verification
- [x] `python -m unittest tests.test_applications_export_sheets -v` — 16/16 OK
- [x] `python -m unittest tests.test_applications_export -v` — 15/15 OK
- [x] `python dev.py test` — 248 tests OK
- [x] `python dev.py validate` — 248 tests OK
- [x] `gspread` declared as first-class dependency in pyproject.toml and requirements.txt

## Follow-up
- PR review and CI pass required before merge.
