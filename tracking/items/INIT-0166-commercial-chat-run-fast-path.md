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

## Follow-up
- First authenticated page load still measures around 5.5 s locally and needs a separate startup/auth/cache pass.
- Downstream offer-detail and send dry-run flows still need a dedicated commercial-readiness slice after the chat no longer blocks the user.
