# INIT-0194 - Sync CV chat context

## Status

DONE

## Scope

Make CV-builder answers saved from the chat refresh the rest of the product
context, so dedicated profile/CV/search pages do not look disconnected from
what the user just said.

## Changes

- Invalidated onboarding, auth gate, profile, CV, assistant, and openings caches
  after every saved CV-builder answer in the main assistant chat.
- Refreshed authenticated user state after the final CV-builder answer.
- Applied the same cache invalidation to the standalone CV builder fallback.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0194 sync CV chat context`.

## Follow-up

Replay the audit flow to verify profile/preferences fields visually reflect the
chat-collected information.
