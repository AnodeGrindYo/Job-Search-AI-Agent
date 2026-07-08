# INIT-0186 - Cache assistant operational widgets

## Status

DONE

## Scope

Reduce repeated loading in the main assistant thread for operational widgets
that can appear during a run: onboarding checklist, clarification questions,
offer qualification summary, and upcoming interviews.

## Changes

- Added persistent query cache keys for onboarding progress and onboarding gate.
- Added persistent query cache key for clarification tasks.
- Added persistent query cache key for the qualification summary.
- Added persistent query cache key for upcoming interviews.
- Invalidated affected cached context after onboarding and clarification writes.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0186 cache assistant operational widgets`.

## Follow-up

Browser-smoke the assistant thread after navigating away and back to confirm
these widgets keep content visible instead of returning to blocking spinners.
