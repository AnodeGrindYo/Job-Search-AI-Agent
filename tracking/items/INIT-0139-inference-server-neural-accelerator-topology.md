# INIT-0139 - Dedicated inference/server topology with neural accelerator awareness

## Metadata

- Status: PLANNED
- Phase: deployment topology / beta operations
- Branch: dev
- Depends on: INIT-0135, INIT-0138
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

The current beta setup uses a dedicated machine with a neural accelerator as a server. The architecture must treat compute resources, queues and model availability as first-class operational state before moving toward cloud commercialization.

## Scope

- Document and implement local server topology metadata: host role, inference capability, tool-execution capability, model availability, queue limits and health checks.
- Expose resource health to admin/operator UI and workflow scheduling.
- Separate inference execution from unsafe tool/browser execution boundaries where applicable.
- Prepare a cloud-compatible provider abstraction without requiring cloud now.

## Out of scope

- No mandatory paid cloud dependency.
- No unsafe browser/tool execution on the same trust boundary without explicit constraints.
- No fake accelerator metrics.

## Acceptance criteria

- [ ] The server reports real or explicitly unavailable local compute/inference health.
- [ ] Workflow scheduling can see queue/capability constraints.
- [ ] Admin surface shows degraded/unavailable model states honestly.
- [ ] The design can later map to cloud providers without replacing core workflow code.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0139-A - model the dedicated beta server and accelerator capabilities
BRANCH: dev
Add local server topology/capability metadata for inference availability, accelerator health when detectable, queue limits and execution boundaries. Expose this through admin/operator APIs and logs. Keep cloud provider abstraction minimal and optional. Do not fake hardware metrics; report unavailable when not measurable. Add tests around capability resolution and degraded states.
```
