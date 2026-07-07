# INIT-0183 - Gate GitHub detection status

## Status

DONE

## Scope

Prevent optional GitHub status loading from running on the reference CV editor
unless a GitHub username has actually been detected in the profile/CV content.

## Changes

- `GithubDetectionBanner` now enables `githubApi.status()` only when a detected
  username exists.
- The banner reuses the shared `github.status` cache key.
- Static commercial fast-path coverage prevents the GitHub status request from
  returning as a default load on non-GitHub profiles.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0183 gate GitHub detection status`.

## Follow-up

- Browser-smoke `/cv?tab=manual` with a non-tech profile and confirm no GitHub
  network call is made before the user explicitly opens the GitHub tab or a
  GitHub URL is detected.
