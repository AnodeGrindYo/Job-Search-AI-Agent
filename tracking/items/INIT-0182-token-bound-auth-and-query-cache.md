# INIT-0182 - Token-bound auth and query cache

## Status

DONE

## Scope

Keep the fast first-paint auth cache safe across token/account changes and
prevent stale query data from leaking between users in the same browser.

## Changes

- The cached UI identity now stores `{ token, identity }` and is reused only
  when the current stored token matches.
- Login clears the old identity and query cache before storing the new token.
- Logout, invalid token, and failed login clear both the cached identity and the
  shared UI query cache.
- Static commercial fast-path coverage now checks token binding and cache
  invalidation in `AuthContext`.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0182 token-bound auth and query cache`.

## Follow-up

- Browser-test switching tokens in the same browser tab and verify no previous
  user's profile, chat widgets, or application lists flash on screen.
