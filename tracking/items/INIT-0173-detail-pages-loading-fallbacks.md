# INIT-0173 - Detail pages loading fallbacks

## Status
DONE

## Scope
Make opening and application detail pages usable when a detail request is slow or invalid: no full-page anonymous spinner, clear page context, retry/back actions, and invalid-id guards.

## Changes
- `OpeningDetailPage` now validates the route id before fetching, shows an immediate contextual loading page with retry/back actions, and uses clean commercial labels.
- `ApplicationDetailPage` now validates the route id before fetching, shows an immediate contextual loading page with retry/back actions, and keeps the existing application workspace once data is loaded.
- Both pages expose empty-state back actions instead of leaving the user in an anonymous spinner/error surface.
- Added regression coverage for detail-page loading fallbacks and id guards.

## Verification
- `.\.venv\Scripts\python.exe -m unittest tests.test_ui_commercial_fast_path -v` passed: 19 tests OK.
- `C:\PERSO\FASTJOBCRAWLER\.tmp\nodeenv\Scripts\npm.cmd run build` passed.
- `python scripts\validate_tracking_governance.py` passed.
- `git diff --check` passed.

## Follow-up
- This improves the detail-page UX when a request is slow; backend/API latency root-cause measurements for specific opening/application ids remain a separate slice.
