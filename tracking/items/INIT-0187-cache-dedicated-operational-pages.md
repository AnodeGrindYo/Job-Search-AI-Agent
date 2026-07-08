# INIT-0187 - Cache dedicated operational pages

## Status

DONE

## Scope

Reduce repeated blocking loads on dedicated pages reachable from the menu or
assistant widgets: onboarding, interviews, interview detail helpers, and company
detail panels.

## Changes

- Added persistent cache for the dedicated onboarding progress page.
- Invalidated onboarding/profile/assistant cache after onboarding writes.
- Added persistent cache for interview agenda, details, techniques, simulation
  detail reuse, and company brief cards.
- Invalidated interview agenda caches after scheduling an interview.
- Added persistent cache for company detail, openings, applications, and
  intelligence panels.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0187 cache dedicated operational pages`.

## Follow-up

Clean remaining technical/raw rendering in company and interview intelligence
surfaces as a separate UI polish item.
