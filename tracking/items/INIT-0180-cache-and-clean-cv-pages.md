# INIT-0180 - Cache and clean CV pages

## Status

DONE

## Scope

Reduce unnecessary loading on the CV pages and avoid loading GitHub status by
default for users whose profile does not indicate a technical portfolio.

## Changes

- Added cache keys to CV profile, onboarding gate, latest generated document,
  skill gaps, generated CV list, and CV reference editor queries.
- GitHub status on the CV next-steps panel is now enabled only when a GitHub
  username exists or the current profile looks technical.
- Saving the reference CV invalidates CV/profile/assistant caches and refreshes
  the editor.
- Cleaned customer-facing CV labels to ASCII text and replaced the tech-specific
  placeholder with a generic professional example.
- Added static commercial fast-path tests for CV cache keys and GitHub gating.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0180 cache and clean CV pages`.

## Follow-up

- Browser-smoke `/cv?tab=manual` on an empty non-tech account and a populated
  account to ensure no GitHub spinner appears by default.
