# INIT-0188 - Remove autopilot technical jargon

## Status

DONE

## Scope

Remove visible `dry-run` wording and raw JSON from the customer-facing autopilot
and dashboard surfaces closest to the normal mission workflow.

## Changes

- Replaced dashboard last-cycle `simulation (dry-run)` wording with
  `preparation uniquement`.
- Replaced the autopilot budget checkbox label with a non-technical external
  action description.
- Replaced the raw JSON result after a manual expert step with a concise
  customer-facing completion message.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0188 remove autopilot technical jargon`.

## Follow-up

Other admin/source/discovery panels still contain explicit dry-run wording and
raw JSON; those should be hidden behind advanced/operator views separately.
