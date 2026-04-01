# INIT-0039: applications create-from-opening CLI command

## Identifier
INIT-0039

## Title
applications create-from-opening CLI command

## Scope
Add `applications create-from-opening` subcommand that turns an existing opening into a tracked application entry. Idempotent — repeated runs update the existing record.

## Status
done

## Files changed
- src/app/cli/applications/create_from_opening.py (new handler)
- src/app/cli/main.py (register subcommand)
- tests/test_applications_create_from_opening.py (new, 13 tests)
- tracking/items/INIT-0039-applications-create-from-opening-cli.md (this file)

## Verification notes
- 13 targeted tests pass (test_applications_create_from_opening)
- 9 applications upsert tests pass
- 31 related applications + CLI tests pass
- 325 total tests via dev.py test: OK
- 325 total tests via dev.py validate: OK
- 325 total tests via launch_tests.py: OK

## Follow-up notes
- None yet
