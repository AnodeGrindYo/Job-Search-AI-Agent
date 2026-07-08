# INIT-0198 - Audit replay commercial chain fixes

## Scope

Fix the critical issues found in the full no-CV confused-user UX audit:

- guided CV chat answers must merge instead of overwriting earlier answers in the same step;
- the guided CV profile must make the mission/profile visible to `/profile` and `auth/me`;
- profile-driven openings must not show a global off-target catalog when target roles exist;
- the replay must be re-run with screenshots after validation.

## Status

Complete.

## Verification notes

Completed on 2026-07-08:

- `git diff --check`
- `.\.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build`
- `.\.venv\Scripts\python.exe -m unittest tests.test_onboarding_reformulator tests.test_server_onboarding tests.test_server_openings tests.test_server_auth tests.test_ui_commercial_fast_path tests.test_scorer tests.test_scorer_profile_driven -v`
- `.\.venv\Scripts\python.exe dev.py validate --skip-tests`
- Full browser replay with screenshots:
  `.tmp/ux_audit_no_cv_confused_user/20260708_111339/rapport.md`

Replay summary: 35 steps, 0 non-ok steps, 0 browser log entries. The replay reaches
guided CV creation, profile/menu checks, openings, opening detail, application
creation, preflight, and returns to the assistant history.

Note: `.\.venv\Scripts\python.exe dev.py validate` without `--skip-tests` timed
out after 15 minutes before producing a final result. The targeted unittest set
above passed on the same repository state before `validate --skip-tests`.

## Follow-up notes

- The local audit data set still has no strict Lyon/Villeurbanne administrative
  offer; the openings API now falls back to a role-matching widened result and
  exposes the current profile's target area in the blocking reason.
- Commit: `ecd927e6`.
