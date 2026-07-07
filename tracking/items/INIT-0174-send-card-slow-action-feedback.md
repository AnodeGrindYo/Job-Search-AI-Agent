# INIT-0174 - Send card slow action feedback

## Status
DONE

## Scope
Improve application send verification UX when the preflight or send action is slow: clear progress copy, no silent endless pending state, and commercial-facing wording.

## Changes
- `SendCard` now shows a commercial-facing slow-verification message when email verification takes more than 4 seconds.
- `SendCard` now shows a separate slow-send message when the real send is waiting on the server.
- The wording confirms that verification sends no email and that the user should not repeat a live send while FastJob waits for the server.
- Added regression coverage for the slow-action messages and timers.

## Verification
- `.\.venv\Scripts\python.exe -m unittest tests.test_ui_commercial_fast_path -v` passed: 19 tests OK.
- `C:\PERSO\FASTJOBCRAWLER\.tmp\nodeenv\Scripts\npm.cmd run build` passed.
- `python scripts\validate_tracking_governance.py` passed.
- `git diff --check` passed.

## Follow-up
- A future backend/API slice can add hard request deadlines or server-side progress for send preflight if specific endpoints still exceed acceptable latency.
