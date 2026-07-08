# INIT-0191 - Clean candidature action panels

## Status

DONE

## Scope

Remove technical wording and raw JSON from candidature action surfaces: batch
letter generation, offer qualification, and form fill plans.

## Changes

- Replaced letter batch dry-run wording with preparation-only wording.
- Replaced letter batch raw JSON with `StructuredKeyValueList`.
- Replaced qualification dry-run wording with preparation-only wording.
- Cached qualification summary and stats by board version.
- Replaced form fill-plan raw JSON fallback with `StructuredKeyValueList`.
- Cleaned mojibake labels in these panels.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0191 clean candidature action panels`.

## Follow-up

Continue hiding advanced discovery/source operator controls from the default
customer path.
