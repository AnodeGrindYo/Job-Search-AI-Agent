# INIT-0176 - Stable async UI refresh

## Status

DONE

## Scope

Reduce repeated visible loading states in the commercial UI by keeping already
loaded content visible during refreshes and adding explicit cache keys to the
offer and GitHub panels that were called out in the no-CV audit.

## Changes

- `AsyncView` now shows the blocking spinner only when no payload is available.
- `AsyncView` keeps existing content visible during background refreshes and
  uses clean ASCII labels instead of mojibake strings.
- The dedicated offers page now caches list payloads per filter/page key.
- The optional GitHub profile panel now caches status, repositories, and skill
  payloads after the user explicitly asks to load that section.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0176 stabilize async UI refresh`.

## Follow-up

- Re-run the long no-CV audit scenario after the next batch of latency fixes to
  measure whether the 20s+ visible waits are gone across chat commands.
