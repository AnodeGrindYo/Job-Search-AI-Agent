# 27 - CLI/API commercial AI agent corrective audit

## Purpose

This document records the corrective audit that turns the CLI/API review into implementation-ready tracking work. It exists because the product already has many promising commercial-beta foundations, but the CLI and API are not yet safe, generic or reliable enough for arbitrary job seekers.

The goal is not to add decorative features. The goal is to remove the blockers that prevent FastJobCrawler from becoming a commercial AI agent usable by any authenticated user who needs to find a job.

## Non-negotiable product standard

A commercial FastJobCrawler CLI/API must satisfy all of these before it can be exposed to real beta users beyond tightly controlled local demos:

1. Every sensitive API and CLI action is authenticated in beta/commercial mode.
2. Every user-owned datum is scoped by user/workspace.
3. No profile, CV, token, application, document, workflow run or artifact leaks across tenants.
4. Dry-run is the default everywhere.
5. Live actions require explicit consent, limits, idempotency and audit logs.
6. Missing profile means PROFILE_REQUIRED, not a hidden Toulouse/AI/Data fallback.
7. CLI commands are understandable by a normal job seeker, while dev/admin internals remain available but separated.
8. API responses, errors, pagination and long-running jobs have stable contracts.
9. Secrets are not stored like normal profile fields and are never leaked in packages, logs, bug reports or responses.
10. A regression matrix proves the product works outside the historical tech/Toulouse use case.

## Audit findings to correct

### Finding 1 â€” Auth router exists but is not mounted

Evidence found during audit:

- `src/app/server/routes/auth.py` defines auth routes.
- `src/app/server/routes/__init__.py` does not include `auth_router` in the API router.
- Therefore `/api/v1/auth/*` is not actually available through the created FastAPI app.

Corrective item: `INIT-0151`.

### Finding 2 â€” Current-user dependency expects a DB boundary that is not consistently provided

Evidence found during audit:

- `src/app/auth/session.py` resolves current user via `request.state.db`.
- Other API routes generally use `Depends(get_db)`.
- No reliable request DB middleware was confirmed during the audit.

Corrective item: `INIT-0151`.

### Finding 3 â€” Sensitive routes are not centrally protected

Sensitive route families must require authentication and, where relevant, authorization:

- profile
- CV import/profile/documents/generation
- applications
- workflow and workflow composite
- settings
- GitHub skills/token routes
- sources/candidates/crawling/discovery
- admin reporting/admin sources
- follow-up/send paths
- WebSocket channels

Corrective item: `INIT-0151`.

### Finding 4 â€” Singleton profile/CV data remains a commercial blocker

Evidence found during audit:

- `src/app/qualification/profile.py` still describes singleton profile persistence and uses `id = 1` behavior.
- `src/app/cv_profile.py` still has singleton-style behavior.
- `src/app/db/bootstrap.py` started adding `user_id` to selected tables, and `src/app/db/ownership.py` exists, but ownership is not enforced universally.

Corrective item: `INIT-0152`.

### Finding 5 â€” Live automation defaults and gates are not safe enough

Evidence found during audit:

- `src/app/workers/continuous.py` has `WorkerConfig.dry_run: bool = False`.
- `src/app/server/routes/workflow.py` has workflow control payloads where dry-run can default unsafe.
- Existing onboarding/consent foundations are not proven as central gates for all irreversible action paths.

Corrective item: `INIT-0153`.

### Finding 6 â€” Product genericity is still not strict enough

Evidence found during audit:

- `TargetProfile` and profile-driven scoring/source packs exist.
- Compatibility defaults still encode Toulouse/AI/Data/DevOps style assumptions.
- The product must fail with a profile-required error in beta/commercial mode instead of falling back to historical defaults.

Corrective item: `INIT-0154`.

### Finding 7 â€” CLI is an operator tool, not yet a product CLI

Evidence found during audit:

- `src/app/cli/main.py` exposes a large internal surface: stubs, debug/proof commands, crawl internals, operator workflows and product commands in the same discovery surface.
- A normal job seeker needs a safe path: doctor, auth/local user, onboarding, CV import, profile, preview, dry-run, review, approve, export.

Corrective item: `INIT-0155`.

### Finding 8 â€” API contract is too prototype-shaped

Evidence found during audit:

- The API surface is broad but does not yet impose a uniform product contract for error envelopes, pagination, idempotency, long-running jobs, cancellation, status and result links.
- Long-running or irreversible actions need durable status semantics, not ad-hoc process state.

Corrective item: `INIT-0156`.

### Finding 9 â€” Workflow runtime is not yet a commercial multi-user runner

Evidence found during audit:

- Workflow control uses in-process/thread-like runtime patterns suitable for local demos.
- Commercial use needs persisted runs, steps, user ownership, status inspection, retry/cancel/resume semantics and per-user limits.

Corrective item: `INIT-0157`.

### Finding 10 â€” Secrets and packaged artifacts are unsafe without hygiene gates

Evidence found during audit:

- The supplied zip contained `.env` and `.git`.
- Token-like GitHub skill routes/profile data require per-user secret handling, not normal profile persistence.
- Logs, diagnostic bundles and exports must redact CVs, secrets and private generated artifacts.

Corrective item: `INIT-0158`.

### Finding 11 â€” No commercial regression matrix yet proves arbitrary-user behavior

Evidence found during audit:

- Existing tests may validate individual components, but the product needs a cross-cutting regression matrix covering arbitrary job seekers and abuse boundaries.

Corrective items: `INIT-0159`, then `INIT-0160`.

## Corrective execution sequence

Strict order:

1. `INIT-0151` â€” auth route mounting, current-user DB boundary, route protection, WebSocket auth.
2. `INIT-0152` â€” tenant isolation and singleton elimination.
3. `INIT-0153` â€” dry-run defaults, consent, quotas, idempotency and audit logs.
4. `INIT-0154` â€” profile-required generic behavior and removal of hidden Toulouse/AI/Data fallback.
5. `INIT-0155` â€” product CLI separation.
6. `INIT-0156` â€” API product contract.
7. `INIT-0157` â€” persistent multi-user workflow runner semantics.
8. `INIT-0158` â€” secrets and packaging hygiene.
9. `INIT-0159` â€” commercial regression matrix.
10. `INIT-0160` â€” commercial readiness gate.

When using the prompt packs in `docs/evolution/28_codex_commercial_hardening_prompt_packs.md`, preserve this order internally even if several items are included in one Codex run.

## Done means evidence, not intent

No item in this chain should be marked DONE unless the implementation has tests and validation notes. A route existing in the code is not enough. The route must be mounted, protected, scoped and covered.

No item in this chain should be marked DONE by adding UI fallback data. Missing data must stay visible as a real backend/product gap.
