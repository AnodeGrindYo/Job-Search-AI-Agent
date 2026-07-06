# INIT-0165 - Remove hardcoded demo profile defaults from commercial paths

## Metadata

- Status: DONE
- Phase: commercial agent hardening / genericity
- Branch: dev
- Depends on: INIT-0154, INIT-0160
- Commits: 71989cf4
- Related docs:
  - `docs/architecture.md`
  - `tracking/items/EVO-MASTER.md`

## Context

FastJob must adapt to any job seeker in any domain. The historical
Toulouse/developer/AI/Data demo profile must not leak into source discovery,
imports, screenshots, launch gates or durable product documentation as a
runtime default.

## Scope

- Remove remaining active Toulouse/developer/AI defaults from commercial or
  operator paths.
- Keep explicit legacy/test fixtures only where they prove backward
  compatibility or guard against regressions.
- Add targeted unittest coverage that sparse real profiles do not inherit
  developer/Toulouse defaults.
- Update durable architecture documentation to match the current product
  promise.

## Out of scope

- Destructive schema removal of historical compatibility columns such as
  `has_toulouse_presence` and `toulouse_relevance_score`.
- Rewriting historical roadmap/rebuild documents that are clearly archival.
- Removing explicit opt-in legacy demo fixtures used by tests.

## Acceptance criteria

- [x] Source discovery query generation never invents developer/tech/Toulouse
  terms for sparse profiles.
- [x] Company import defaults do not assume Toulouse.
- [x] Email screenshot defaults do not assume Toulouse or an AI engineer title.
- [x] Launch gates and durable architecture docs use neutral examples.
- [x] Targeted `unittest` coverage passes.

## Verification notes

- Use `unittest`, not pytest.
- Run targeted tests for source packs, company import/API defaults and email
  screenshot rendering.
- Run tracking governance after tracker edits.
- Do not run full `python dev.py validate` unless needed; it is expensive and
  this item is bounded.

## Implementation log

- INIT-0165-A (DONE, commit 71989cf4): remove active demo-profile defaults
  from source query generation, company import API defaults, screenshot identity
  defaults, beta launch gate sample profile and architecture documentation.
  Also restrict the legacy `toulouse_local` source pack so it is selected only
  when the active TargetProfile explicitly targets the Toulouse area; a generic
  French developer profile no longer receives Toulouse-local sources.
  Validation: `python -m unittest tests.test_source_packs tests.test_companies_import_csv tests.test_email_screenshot -v`
  passed with 70 tests OK; `rg` check for removed active default strings
  returned no matches; `python scripts/validate_tracking_governance.py` passed.
  Full `python dev.py validate` not run because this bounded change has targeted
  coverage and the full validation is known to take more than 50 minutes.
