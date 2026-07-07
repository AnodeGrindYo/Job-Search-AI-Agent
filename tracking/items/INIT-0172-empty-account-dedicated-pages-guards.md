# INIT-0172 - Empty account dedicated pages guards

## Status
DONE

## Scope
Apply the empty-account mission guard to dedicated pages for applications, analytics and companies so direct navigation does not show premature filters, empty dashboards or long loading states.

## Changes
- `ApplicationsPage` now reads the cached profile first, disables the applications query until a usable mission exists, hides batch-letter generation on empty accounts, and shows a clear assistant return action.
- `AnalyticsPage` now disables funnel/pipeline/discovery/source/machine/monitoring queries until a usable mission exists and shows a first-mission empty state instead of zero dashboards.
- `CompaniesPage` now disables CRM listing until a usable mission exists, hides import/batch/sync actions on empty accounts, and shows a clear mission definition action.
- Cleaned the most visible mojibake labels in the rewritten companies page.
- Added regression coverage for dedicated-page guards.

## Verification
- `.\.venv\Scripts\python.exe -m unittest tests.test_ui_commercial_fast_path -v` passed: 18 tests OK.
- `C:\PERSO\FASTJOBCRAWLER\.tmp\nodeenv\Scripts\npm.cmd run build` passed.
- `python scripts\validate_tracking_governance.py` passed.
- `git diff --check` passed.

## Follow-up
- Offer-detail loading and application-detail downstream readiness still need dedicated slices.
