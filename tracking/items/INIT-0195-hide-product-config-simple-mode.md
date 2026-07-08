# INIT-0195 - Hide product config in simple mode

## Status

DONE

## Scope

Keep the standard settings page focused on the user's account and controls; hide
the product configuration summary unless advanced mode is explicitly enabled.

## Changes

- Added `useViewMode` to settings.
- Hid the product configuration card behind advanced mode.
- Reworded the settings subtitle away from "configuration visible du produit".

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0195 hide product config simple mode`.

## Follow-up

Browser-smoke `/settings` in simple and advanced modes.
