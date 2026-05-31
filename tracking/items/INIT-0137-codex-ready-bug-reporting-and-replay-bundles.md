# INIT-0137 - Codex-ready bug reporting, diagnostics and replay bundles

## Metadata

- Status: PLANNED
- Phase: observability / beta diagnostics
- Branch: dev
- Depends on: INIT-0135, INIT-0136, INIT-0134
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

When a tester hits a bug in demo.html or the API, the product should produce a sanitized bug report that contains enough context for future Codex sessions to reproduce and fix the problem without exposing sensitive user data.

## Scope

- Add a bug-report endpoint/model with title, description, severity, route/action, user-visible error, correlation id, recent sanitized logs and environment metadata.
- Add demo.html bug-report UI linked to failed actions and manual feedback.
- Create downloadable local diagnostic bundles with redacted request/response excerpts, run ids, schema/app versions and reproduction steps.
- Define a Codex handoff format with exact files, commands and observed failure.

## Out of scope

- No automatic upload of sensitive bundles.
- No raw CV/application data in bug bundles.
- No vague bug report without reproduction context.

## Acceptance criteria

- [ ] A failed UI action can generate a bug report with correlation id and sanitized diagnostics.
- [ ] Bug reports are persisted and listable by admin/operator.
- [ ] The generated Codex handoff contains concrete reproduction steps and validation commands.
- [ ] Tests cover redaction and bug-report persistence.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0137-A - add bug reports and Codex-ready sanitized diagnostic bundles
BRANCH: dev
Implement a local bug-reporting model/API and demo.html integration for failed actions. Include correlation ID, action, route, visible error, sanitized logs, environment metadata and reproduction steps. Add a Codex handoff text export with files/commands/failure summary. Redact sensitive user data. Add unittest coverage. Do not auto-upload bundles anywhere.
```
