# INIT-0192 - Guard operator routes

## Status

DONE

## Scope

Prevent normal users from reaching operator/admin panels by direct URL when the
menu hides them in simple mode.

## Changes

- Added `AdvancedRoute` wrapper in the authenticated route table.
- Guarded `/sources` and `/sources/:sourceId` behind advanced mode.
- Guarded `/discovery` and `/exports` behind advanced mode and admin access.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0192 guard operator routes`.

## Follow-up

Decide whether `/forms` and `/analytics` should also be direct-route guarded or
kept reachable as post-mission support surfaces.
