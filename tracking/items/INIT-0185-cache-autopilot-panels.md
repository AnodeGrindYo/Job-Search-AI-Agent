# INIT-0185 - Cache autopilot panels

## Status

DONE

## Scope

Reduce repeated loading on the dedicated autopilot page by caching the status,
mission state, consent, and session panels while preserving realtime refreshes.

## Changes

- Added `workflow.status` cache key to the engine panel.
- Added `game.state` cache key to the command center panel.
- Added `game.consent` cache key to the consent panel.
- Added `game.session` cache key to the session panel.
- Realtime event refreshes still update these panels silently.
- Added static commercial fast-path assertions for the autopilot cache keys.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0185 cache autopilot panels`.

## Follow-up

- Browser-smoke `/autopilot` after navigating away and back to verify the
  panels keep their last content instead of returning to blocking spinners.
