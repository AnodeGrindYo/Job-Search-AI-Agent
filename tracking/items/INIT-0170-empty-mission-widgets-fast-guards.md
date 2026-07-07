# INIT-0170 - Empty mission widgets fast guards

## Status
DONE

## Scope
Remove avoidable loading states for empty/new accounts when the user opens offers or asks for companies before FastJob has a usable mission.

## Changes
- `/openings` now reuses the shared profile cache and does not call the openings API until the profile contains a usable mission signal.
- The assistant companies widget now checks the cached profile before fetching companies.
- On empty/new accounts, the companies widget shows a clear prerequisite message in the chat instead of loading a CRM-style table.
- Added regression coverage for both guards.

## Verification
- `.\.venv\Scripts\python.exe -m unittest tests.test_ui_commercial_fast_path -v` passed: 15 tests OK.
- `python scripts\validate_tracking_governance.py` passed.
- `git diff --check` passed.
- `npm run build` via the global npm shim failed because `node.exe` is not on the global PATH.
- Re-ran the frontend build with the repo-local toolchain: `C:\PERSO\FASTJOBCRAWLER\.tmp\nodeenv\Scripts\npm.cmd run build` passed.

## Follow-up
- Empty applications, stats and downstream offer-detail flows still need their own UX/performance slices.
