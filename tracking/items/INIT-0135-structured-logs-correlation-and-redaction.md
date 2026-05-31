# INIT-0135 - Structured logs, correlation IDs and privacy redaction

## Metadata

- Status: PLANNED
- Phase: observability / beta diagnostics
- Branch: dev
- Depends on: INIT-0131, INIT-0132
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

To support testers and later Codex-assisted bug resolution, every important operation needs structured, searchable, privacy-aware logs with correlation ids. Existing execution logs are useful but not sufficient for multi-user beta diagnostics.

## Scope

- Introduce request/run/action correlation ids propagated through API, workflow, crawler, generator, applier and WebSocket events.
- Add structured log records with level, event type, user/workspace when available, route/step, duration, status and sanitized error data.
- Implement redaction rules for CVs, emails, phone numbers, addresses, tokens, cookies and generated letters.
- Expose recent diagnostics to admin/operator surfaces without leaking other users data.

## Out of scope

- No raw CV or secret dumps in logs.
- No expensive third-party observability dependency required for local mode.
- No logging of passwords/session tokens.

## Acceptance criteria

- [ ] A failed demo action has a correlation id visible in UI and server logs.
- [ ] Structured logs can be filtered by user/workspace/run/action without exposing sensitive content.
- [ ] Tests cover redaction of common sensitive values.
- [ ] Existing `execution_logs` behavior is preserved or migrated explicitly.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0135-A - add structured diagnostics with correlation IDs and redaction
BRANCH: dev
Implement local-first structured diagnostics. Propagate correlation IDs from API requests into workflow actions and WebSocket events. Add privacy redaction for CV/email/phone/address/tokens/session data. Expose recent sanitized diagnostics for admin/debug usage. Add unittest coverage for correlation and redaction. Do not add a paid external observability service.
```
