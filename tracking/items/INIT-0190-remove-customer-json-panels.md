# INIT-0190 - Remove customer JSON panels

## Status

DONE

## Scope

Replace raw JSON rendering in customer-visible company and interview panels with
structured readable lists.

## Changes

- Added `StructuredKeyValueList` for nested arrays and objects.
- Replaced raw JSON in company intelligence details.
- Replaced raw JSON in interview company briefs.
- Replaced raw JSON in salary preparation output.
- Cleaned technical/simulation wording in the company intelligence refresh card.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0190 remove customer JSON panels`.

## Follow-up

Apply the same structured rendering to advanced export/discovery/source panels
after deciding which of those should remain visible outside advanced mode.
