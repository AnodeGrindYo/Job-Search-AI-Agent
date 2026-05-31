# INIT-0141 - Business model, pricing, unit economics and profitability gates

## Metadata

- Status: PLANNED
- Phase: commercialization / industrialization
- Branch: dev
- Depends on: INIT-0136, INIT-0140
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

The commercial plan needs a business model before cloud costs and product scope explode. FastJobCrawler should be evaluated as a real-world autonomy/productivity product, not merely a job-board aggregator.

## Scope

- Define candidate customer segments and value propositions: job seekers, career switchers, freelancers, bootcamp graduates, agencies, schools or B2B outplacement.
- Define pricing hypotheses: free beta, paid monthly, success-fee constraints, local-first license, assisted service, B2B seat plans and premium automation.
- Model unit economics: compute, crawling, storage, email/sendability, support, bug resolution, onboarding and cloud costs.
- Define metrics that decide pricing and cloud go/no-go.

## Out of scope

- No legal-risky success fee model without review.
- No claims of profitability without measured costs.
- No forced cloud cost before beta retention/value is demonstrated.

## Acceptance criteria

- [ ] At least three monetization models are compared with risks and data needed.
- [ ] The preferred beta-to-paid path is stated with measurable gates.
- [ ] Telemetry needed for unit economics is mapped to INIT-0136.
- [ ] Commercial plan distinguishes local-first, hosted and managed-service costs.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0141-A - define business model and profitability gates
BRANCH: dev
Create a grounded business-model document and tracker update. Compare subscription, local-first license, managed-service/assisted job search, B2B seats and premium automation. Model expected costs: compute, cloud, crawling, email/sendability, storage, support and bug resolution. Define beta metrics needed to choose pricing. Do not implement billing yet.
```
