# INIT-0204 - Delete legacy frontend before rebuild

Status: DONE

Scope:
- Preserve a local archive of the current frontend before deletion.
- Remove the legacy React frontend source tree from `ui/`.
- Keep backend, Docker, CI, and frontend-related tests coherent while the new UI is rebuilt from scratch.

Verification notes:
- Local archive created before deletion at `.tmp/archives/frontend_current_20260708_202030/`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_ui_commercial_fast_path tests.test_local_ui_ux_checklist tests.test_docker_deployment tests.test_server_ui -v` passed, 14 tests.
- `git diff --check` passed.
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` passed.
- `.\.venv\Scripts\python.exe dev.py validate` passed, 3801 tests, 9 skipped.

Follow-up notes:
- Requested after repeated UX failures in the legacy frontend. The next frontend must be designed as a chat-first delegated job-search agent instead of a classic multi-page app.
