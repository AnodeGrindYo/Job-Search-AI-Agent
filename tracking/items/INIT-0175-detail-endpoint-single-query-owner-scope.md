# INIT-0175 - Detail endpoint single query owner scope

## Status
DONE

## Scope
Reduce backend work for opening/application detail endpoints and fix opening detail application counts to reflect the authenticated user.

## Changes
- `GET /openings/{id}` now loads detail in a single query instead of fetching the opening first and then reloading detail.
- Opening detail `applications_count` is now scoped to the authenticated user instead of counting other users' applications.
- `GET /applications/{id}` now loads the owner-scoped detail directly instead of doing a preliminary `get_application_by_id` call and then a second detail query.
- Saved application mutations still use a defensive helper to reload the persisted detail after writes.
- Added regression coverage for owner-scoped opening application counts and for avoiding preliminary detail fetches.

## Verification
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_openings tests.test_server_applications tests.test_ui_commercial_fast_path -v` passed: 43 tests OK.
- `C:\PERSO\FASTJOBCRAWLER\.tmp\nodeenv\Scripts\npm.cmd run build` passed.
- `python scripts\validate_tracking_governance.py` passed.
- `git diff --check` passed.

## Follow-up
- If a specific production database still shows slow detail endpoints, run query-plan measurements on that database and add targeted indexes rather than guessing.
