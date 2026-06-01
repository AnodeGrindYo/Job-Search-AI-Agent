# INIT-0156 - API product contract, jobs, pagination, errors and idempotency

## Metadata

- Status: HIGH-PRIORITY
- Phase: commercial agent hardening / API contract
- Branch: dev
- Depends on: INIT-0151, INIT-0152, INIT-0153, INIT-0154
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/26_hardcoded_personalization_debt_inventory.md`
  - `docs/evolution/27_cli_api_commercial_agent_corrective_audit.md`
  - `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`


## Context

The audit found that the API surface is rich but still shaped like an internal prototype. Commercial usage requires stable contracts for errors, pagination, long-running jobs, cancellation, idempotency and user-visible status.

Routes that trigger long-running or sensitive behavior should create inspectable job/run resources rather than hiding state in process memory or returning ad-hoc responses.

## Scope

- Define a consistent API error envelope with codes for unauthenticated, unauthorized, profile-required, consent-required, quota-exceeded, duplicate-action, validation, unavailable dependency and internal errors.
- Add pagination/filtering standards to list endpoints that expose openings, companies, applications, sources, documents, runs and audit events.
- Add idempotency keys or equivalent for create/send/apply/follow-up operations.
- Normalize long-running workflow/search/application actions as job/run resources with status, progress, cancellation and result links.
- Add OpenAPI/schema consistency tests where practical.

## Out of scope

- No public API marketing docs yet.
- No breaking route rename without compatibility alias or migration note.
- No hiding missing backend state with UI-only state.

## Acceptance criteria

- [ ] User-facing API errors are predictable and machine-readable.
- [ ] List endpoints have bounded pagination and deterministic ordering.
- [ ] Duplicate POST/send/apply/follow-up actions are safely idempotent or rejected with a duplicate code.
- [ ] Long-running actions expose a status resource and cancellation path where applicable.
- [ ] Tests cover error envelopes, pagination bounds, idempotency and job status lifecycle.


## Verification notes

- Use `unittest`, not pytest.
- Run the narrow impacted test suite first, then `python dev.py validate` before claiming DONE.
- Run `python scripts/validate_tracking_governance.py` when available after tracker edits.
- Run `git diff --check -- tracking docs src tests scripts` before commit.
- No fake/fallback business data may be introduced to hide missing backend behavior.
- Any live-send, crawler, token or CV handling change must include tests for failure and abuse boundaries, not only happy paths.


## Prompt executable

```markdown
ITEM: INIT-0156-A - standardize commercial API contract and job lifecycle
BRANCH: dev
Standardize the API contract for commercial use. Add a consistent error envelope and error codes for auth, authorization, profile-required, consent-required, quota exceeded, duplicate action, validation, unavailable dependency and internal failures. Add bounded pagination and deterministic ordering to user-facing list endpoints. Add idempotency keys or equivalent safeguards for create/send/apply/follow-up operations. Normalize long-running search/workflow/application actions as inspectable job/run resources with status, progress, result links and cancellation where applicable. Add unittest coverage for error envelopes, pagination bounds, idempotency, duplicate handling and job lifecycle. Run targeted tests and python dev.py validate.
```
