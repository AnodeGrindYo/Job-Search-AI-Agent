# INIT-0189 - Clean autopilot run history

## Status

DONE

## Scope

Make the mission history page readable and fast enough for normal users after a
run: no mojibake, no raw `dry_run` status, no repeated blocking loads when
opening the same session.

## Changes

- Rewrote run-history visible labels to clean ASCII French.
- Added persistent cache for run list pages and selected run details.
- Replaced the `dry_run` status badge shown in the session modal with
  `Preparation uniquement`.
- Added human labels for common backend status values in `StatusBadge`.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0189 clean autopilot run history`.

## Follow-up

The dedicated discovery/source operator panels still expose raw JSON and
dry-run wording; they should be hidden behind an advanced/operator view.
