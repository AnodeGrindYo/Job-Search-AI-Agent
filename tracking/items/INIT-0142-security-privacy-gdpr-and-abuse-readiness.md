# INIT-0142 - Security, privacy, GDPR and abuse-readiness baseline

## Metadata

- Status: PLANNED
- Phase: commercialization / safety and compliance baseline
- Branch: dev
- Depends on: INIT-0131, INIT-0132, INIT-0135, INIT-0136, INIT-0137
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/22_commercial_beta_genericization_masterplan.md`
  - `docs/evolution/23_target_profile_multi_user_contract.md`
  - `docs/evolution/24_observability_bug_telemetry_contract.md`
  - `docs/evolution/25_commercialization_cloud_business_model.md`

## Context

The product handles CVs, identity data, job applications, emails and potentially automated interactions with third-party websites. Before commercialization, the tracker needs a security/privacy baseline.

## Scope

- Define data inventory, lawful basis/consent mapping, retention, export and deletion workflows.
- Add security requirements for sessions, CSRF/CORS, rate limits, secrets, file upload scanning, path traversal, prompt injection and SSRF-like crawling risks.
- Define abuse controls for automated sends, spam risk, third-party ToS risk and audit logs.
- Map GDPR user rights to product/API tasks.

## Out of scope

- No pretending to be legally compliant without implementation and review.
- No raw secret/CV logging.
- No automated mass sending without consent/rate limits/audit.

## Acceptance criteria

- [ ] A data inventory exists for all sensitive user data categories.
- [ ] Deletion/export requirements are turned into concrete future items.
- [ ] Security hardening checklist covers auth, sessions, API, crawler, uploads and automation.
- [ ] Known legal/ToS risks are documented honestly.

## Verification notes

- This item is part of the commercial beta readiness pivot.
- Product tests must use `unittest`, not pytest.
- Changes must be incremental and must not hide backend gaps with fake/fallback business data.
- Run `python scripts/validate_tracking_governance.py` after tracker updates when available.
- Run targeted unittest suites plus `python dev.py validate` before claiming implementation ready.

## Prompt executable

```markdown
ITEM: INIT-0142-A - create security/privacy/GDPR baseline from current code
BRANCH: dev
Produce a security/privacy baseline doc and tracker update grounded in the codebase. Inventory personal data, CVs, generated documents, accounts, sessions, telemetry, logs, crawler data and send attempts. Define GDPR export/delete/retention requirements, auth/session/API/upload/crawler hardening, prompt-injection and abuse/rate-limit controls. Do not claim legal compliance; create concrete implementation follow-up items.
```
