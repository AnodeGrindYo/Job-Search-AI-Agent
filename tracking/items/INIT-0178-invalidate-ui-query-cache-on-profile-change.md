# INIT-0178 - Invalidate UI query cache on profile change

## Status

DONE

## Scope

Keep the faster cached UI honest after profile, CV, GitHub, or workspace
mutations. The user must not see stale empty-account widgets after giving
FastJob usable information.

## Changes

- Added `invalidateQueryCache` to the shared `useQuery` hook.
- Profile preference saves invalidate profile, assistant, and openings caches.
- CV imports and degraded CV creation invalidate profile, assistant, and
  openings caches before refreshing the assistant context.
- Chat-based CV construction invalidates the same caches after the final saved
  answer.
- Workspace reset clears the full UI query cache.
- GitHub token save/extract clears the GitHub-specific caches.
- Added static commercial fast-path assertions for cache invalidation.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0178 invalidate UI query cache on profile change`.

## Follow-up

- Browser-smoke a no-CV to CV-created run and verify that the offer/profile
  widgets unlock without a page reload.
