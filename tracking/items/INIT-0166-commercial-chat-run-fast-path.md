# INIT-0166 - Commercial chat run fast path

## Status
DONE

## Scope
Make the commercial web UI usable for a first-run job-search mission by removing avoidable waits from the chat and preventing empty accounts from falling into misleading offer-list loading states.

## Changes
- Route common assistant commands locally before backend streaming.
- Keep CV questionnaire progression deterministic and immediate while persistence happens in the background.
- Make assistant link tiles real navigation links.
- Hide GitHub from the default profile assistant path.
- Prevent the default `remote_level=any` profile value from unlocking the offers list.
- Keep `GET /auth/me` cheap by moving detailed onboarding resolution out of the first-render path.
- Make assistant offers/applications widgets read the actual paginated API shape and avoid global offers on empty profiles.
- Stop opening the realtime WebSocket from the global top bar; realtime now starts only when a page explicitly subscribes.
- Make frontend telemetry non-blocking: it now uses a direct consent read with a short SQLite busy timeout and never creates onboarding state.
- Add an explicit SVG favicon to remove the browser console 404 during demos.

## Verification
- `python -m unittest tests.test_ui_commercial_fast_path tests.test_server_auth -v` passed: 18 tests OK.
- `npm run build` passed for the React UI bundle.
- `python scripts/validate_tracking_governance.py` passed.
- `git diff --check` passed.
- `python dev.py validate` was attempted on the current state but timed out after 30 minutes, so full validation is not claimed green.
- Post-fix Selenium quick check:
  - CV start: 104 ms.
  - First CV answer: 177 ms.
  - Chat command "offres": 522 ms.
  - Chat command "candidatures": 178 ms.
  - Chat command "auto-pilote": 149 ms.
  - Chat command "profil": 145 ms.
  - No timeout on the checked chat commands.
- Post-auth API latency after the auth fast path: `/auth/me`, `/profile`, `/openings/937`, `/applications`, and `/workflow/status` measured around 15-46 ms locally.
- Post-telemetry-fix Selenium smoke check:
  - Home: 255-581 ms.
  - Offer detail: 624-640 ms.
  - "Postuler" to application detail: 545 ms.
  - Applications list: 561 ms.
  - Browser console: no errors in the final short smoke check.

## Follow-up
- First authenticated page load now measures under 1 s in the Selenium smoke path, but full validation is still not green because `python dev.py validate` timed out.
- Downstream offer-detail and send dry-run flows still need a dedicated commercial-readiness slice after the chat no longer blocks the user.
