# INIT-0181 - Auth cached first paint

## Status

DONE

## Scope

Reduce the full-screen loading delay on return visits by rendering the
authenticated shell immediately when a valid-looking local token and cached
identity are already present.

## Changes

- Added a small local `fastjob.me` identity cache in the UI auth context.
- `AuthProvider` now initializes as authenticated from that cache when a token
  exists, while still calling `/auth/me` as the authoritative refresh.
- Successful `/auth/me` and token login refresh the cache.
- Logout, invalid token, and failed login clear the cached identity.
- Added static commercial fast-path coverage for this first-paint behavior.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0181 auth cached first paint`.

## Follow-up

- Browser-measure first return to `/` with an existing token and compare against
  the previous 5s+ perceived first screen wait.
