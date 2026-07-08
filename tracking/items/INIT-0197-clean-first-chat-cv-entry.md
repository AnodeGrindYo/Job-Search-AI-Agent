# INIT-0197 - Clean first chat CV entry

## Status

DONE

## Scope

Make the first empty-account chat screen more commercial and remove operator-style CV import controls from simple mode.

## Changes

- Rewrote the first-run assistant message to state the product action plainly and keep CV construction in the discussion.
- Hid the raw text CV import disclosure behind advanced mode.
- Renamed the advanced raw-text fallback to a customer-readable label.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- Browser smoke replay against `127.0.0.1:8421` with screenshots under `.tmp/ux_audit_no_cv_confused_user/current_smoke`.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0197 clean first chat CV entry`.

## Follow-up

Continue browser replay through profile completion, offer review, application preparation, preflight, and send authorization.
