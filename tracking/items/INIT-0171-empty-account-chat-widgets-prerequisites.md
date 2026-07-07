# INIT-0171 - Empty account chat widgets prerequisites

## Status
DONE

## Scope
Make chat commands for applications, statistics, companies and autopilot commercial-facing on empty accounts: no unnecessary data panels, no premature start button, and clear next action in the conversation.

## Changes
- The companies chat intent now renders the guarded companies widget instead of a static navigation-only panel.
- Applications, analytics and autopilot chat widgets now read the cached profile before fetching their heavier endpoint.
- On empty accounts, those widgets show a clear prerequisite and a next action in the conversation instead of tables, charts or premature start controls.
- The autopilot widget no longer exposes a start/stop action before a usable mission exists.
- The frontend widget type contract now includes `companies`.

## Verification
- `.\.venv\Scripts\python.exe -m unittest tests.test_ui_commercial_fast_path -v` passed: 17 tests OK.
- `C:\PERSO\FASTJOBCRAWLER\.tmp\nodeenv\Scripts\npm.cmd run build` passed.
- `python scripts\validate_tracking_governance.py` passed.
- `git diff --check` passed.

## Follow-up
- Dedicated pages such as `/applications`, `/analytics`, `/companies` can still get their own empty-account guards; this slice fixed the chat widgets from the audit.
