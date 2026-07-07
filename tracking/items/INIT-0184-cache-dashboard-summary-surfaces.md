# INIT-0184 - Cache dashboard summary surfaces

## Status

DONE

## Scope

Avoid repeated dashboard summary loads when the user opens the dashboard or asks
for overview/scale widgets in the assistant.

## Changes

- Added a shared `dashboard.current` query cache key to the dashboard page.
- Reused the same cache key in assistant overview and scale widgets.
- Cleaned visible dashboard/overview/scale labels to ASCII customer-facing text.
- Added static commercial fast-path coverage for shared caching and clean labels.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0184 cache dashboard summary surfaces`.

## Follow-up

- Measure repeated "vue d'ensemble" and dashboard navigation in the browser
  smoke run.
