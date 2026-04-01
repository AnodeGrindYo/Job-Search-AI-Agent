# INIT-0035: Openings export-sheets CLI

## Identifier
INIT-0035

## Title
Openings export-sheets CLI command (Google Sheets)

## Scope
Add `openings export-sheets` CLI command that exports filtered job openings
to a Google Sheets worksheet.  Reuses shared query/conversion logic factored
from `openings_export.py` into `_openings_export_common.py`.

Also closes INIT-0034 dependency gap by declaring `gspread` as a first-class
dependency in `pyproject.toml` and `requirements.txt`.

## Status
done

## Verification
- [x] `python -m unittest tests.test_applications_export_sheets -v` — 16/16 OK
- [x] `python -m unittest tests.test_openings_export_sheets -v` — 17/17 OK
- [x] `python -m unittest tests.test_openings_export -v` — 16/16 OK (regression)
- [x] `python -m unittest tests.test_openings_list -v` — 8/8 OK (regression)
- [x] `python -m unittest tests.test_openings_inspect -v` — 6/6 OK (regression)
- [x] `python -m unittest tests.test_applications_export -v` — 15/15 OK (regression)
- [x] `python -m unittest tests.test_cli -v` — 19/19 OK (regression)
- [x] `python dev.py test` — 265 tests OK
- [x] `python dev.py validate` — 265 tests OK
- [x] `python launch_tests.py` — 265 tests OK

## Follow-up
- PR review and CI pass required before merge.
