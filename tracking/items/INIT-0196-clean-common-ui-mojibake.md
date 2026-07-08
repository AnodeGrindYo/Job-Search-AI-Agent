# INIT-0196 - Clean common UI mojibake

## Status

DONE

## Scope

Remove visible mojibake from common UI controls used across the app.

## Changes

- Cleaned advanced-mode toggle title and label text.
- Cleaned default chat composer placeholder and hint text.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0196 clean common UI mojibake`.

## Follow-up

Continue scanning customer-visible surfaces during browser audit replays.
