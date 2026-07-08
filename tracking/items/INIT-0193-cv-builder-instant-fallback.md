# INIT-0193 - CV builder instant fallback

## Status

DONE

## Scope

Make the standalone CV chat builder follow the same product rule as the main
assistant CV flow: deterministic next questions must appear immediately, while
backend persistence runs in the background.

## Changes

- Removed composer locking while the backend saves a CV-builder answer.
- Appended the next deterministic question before calling the onboarding API.
- Kept backend save errors visible through a toast without losing chat history.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0193 cv builder instant fallback`.

## Follow-up

Replay the browser audit to measure the actual CV-builder path end to end.
