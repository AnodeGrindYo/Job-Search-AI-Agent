# INIT-0140 - Cloud commercialization architecture and deployment plan

## Metadata

- Status: PLANNED
- Phase: commercialization / industrialization
- Branch: dev
- Depends on: INIT-0131, INIT-0132, INIT-0138, INIT-0139
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

Commercialization may require cloud deployment, but the product must not jump to expensive infrastructure before the beta value loop is measured. The tracker needs an explicit migration path from local dedicated server to cloud-ready deployment.

## Scope

- Define deployment options: local-first beta server, single-tenant hosted, multi-tenant cloud, hybrid inference and BYO-key modes.
- Specify security, data isolation, backup, restore, monitoring, scaling, cost controls and failure modes for each option.
- Define cloud migration gates based on beta telemetry and unit economics.
- Prepare environment/config contracts for secrets, domain, HTTPS, database, storage, background workers and queues.

## Out of scope

- No premature Kubernetes or expensive cloud stack if not justified.
- No cloud-only architecture that breaks local-first usage.
- No storing user secrets without a secret-management plan.

## Acceptance criteria

- [ ] A beta/local deployment path remains supported.
- [ ] A cloud deployment path is defined with cost and security assumptions.
- [ ] Commercial scaling gates are explicit and measurable.
- [ ] The plan identifies which modules must be stateless, tenant-scoped or worker-backed.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0140-A - write cloud commercialization deployment plan grounded in current code
BRANCH: dev
Produce a docs/tracker slice first: map current local beta architecture to commercial deployment options (local-first server, single-tenant hosted, multi-tenant cloud, hybrid inference/BYO-key). Define security, tenant isolation, backups, monitoring, worker queues, secrets, storage and cost gates. Do not implement cloud infrastructure yet. Include concrete follow-up items only after the plan is grounded in existing code.
```
