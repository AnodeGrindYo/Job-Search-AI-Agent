# INIT-0169 - Onboarding deterministic prefill

## Status
DONE

## Scope
Make CV-chat answers immediately useful in profile/preferences by extracting obvious target roles, skills, tools, geography and constraints without waiting for the LLM.

## Changes
- `reformulate_step` now returns a deterministic structured payload in the normal product path, before any LLM call.
- The deterministic path extracts obvious CV/profile fields from raw chat answers: skills, target roles, remote preference, onsite zones, raw experiences and review notes.
- Existing tests that inject `generate_fn` still cover the LLM path.

## Verification
- `python -m unittest tests.test_onboarding_reformulator tests.test_ui_commercial_fast_path -v` passed: 26 tests OK.
- `npm run build` passed in the previous validation pass for the unchanged UI bundle.
- `python scripts/validate_tracking_governance.py` passed.
- `git diff --check` passed.
- API smoke after server restart:
  - `POST /onboarding/step/2` returned in 88.8 ms and persisted skills.
  - `POST /onboarding/step/3` returned in 44.1 ms and persisted target roles, `remote_level=hybrid`, `onsite_zones=["Lyon", "Villeurbanne"]`.
  - `GET /profile` returned in 29.9 ms with those fields populated.

## Follow-up
- This is intentionally conservative. A later slice can improve extraction quality, but the UI no longer needs to wait on the LLM to prefill obvious preferences.
