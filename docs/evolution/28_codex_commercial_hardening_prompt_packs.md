# 28 - Codex prompt packs for commercial CLI/API hardening

## Purpose

The tracker now has standalone corrective items INIT-0150 through INIT-0160. To reduce prompt count, Codex may execute grouped prompt packs if it has enough context and the repository is in a clean green state.

If a grouped prompt fails, becomes too broad, or causes test churn, fall back immediately to the standalone item prompt inside the relevant tracking item. Do not continue broad speculative edits after failures.

## Global execution rules for all packs

- Use `unittest`, not pytest.
- Start from `dev` unless EVO-MASTER says otherwise.
- Do not modify `.github/copilot-instructions.md` unless the user explicitly asks.
- Do not add fake/fallback business data to hide missing backend behavior.
- Keep dry-run as the default.
- Do not create live-send shortcuts.
- Preserve local dev compatibility, but never let local dev mode silently become beta/commercial behavior.
- Use explicit owner scoping for user data.
- Add tests for negative and abuse paths, not only happy paths.
- Run targeted tests before full validation.
- Run `python dev.py validate` before claiming a pack is complete.
- Update tracking notes honestly with what passed, what failed, and what remains.

## Recommended minimal prompt count

### Pack 1 â€” P0 secure multi-user safety foundation

Covers: `INIT-0151`, `INIT-0152`, `INIT-0153`, `INIT-0158`.

Use this first. It handles the commercial blockers that can create security, privacy or irreversible-action risk.

```markdown
PACK: COMMERCIAL-HARDENING-P1
ITEMS: INIT-0151, INIT-0152, INIT-0153, INIT-0158
BRANCH: dev

Implement the P0 secure multi-user safety foundation for FastJobCrawler.

1. Mount and fix auth:
- Mount the existing auth router under /api/v1.
- Fix current-user resolution so it uses the same DB dependency model as the rest of the API, or add a tested request DB middleware if that is cleaner.
- Prove /api/v1/auth routes are actually exposed by create_app().

2. Protect sensitive routes:
- Require authentication for profile, CV, applications, workflow, workflow_composite, settings, GitHub skills, sources, followup and any write endpoint.
- Require admin authorization for admin_reporting/admin_sources/operator routes.
- Keep health and deliberately public routes public only if documented.
- Add WebSocket auth or fail unauthenticated connections closed.

3. Finish tenant isolation:
- Eliminate singleton user_profile/cv_profile behavior in beta/commercial paths.
- Replace id=1 assumptions with current-user scoped persistence.
- Provide safe migration/claim behavior for existing local singleton rows.
- Scope profile, CV documents, applications, workflow runs, generated artifacts, settings, GitHub skills tokens and exports by user/workspace.
- Prove user A cannot read, mutate, export or control user B data.

4. Harden live automation:
- Make dry_run=True the default everywhere: CLI, API payloads, WorkerConfig, workflow control and continuous/autopilot paths.
- Add a central gate blocking send/apply/follow-up/webform/API live actions unless the current authenticated user is onboarded, has active consent, explicit limits and explicit live intent.
- Add quotas, idempotency and append-only audit events for allowed and blocked actions.

5. Harden secrets and packaging:
- Ensure package/export helpers exclude .env, .git, local DBs, raw CVs, private artifacts and private logs by default.
- Add/update .env.example and doctor checks.
- Replace GitHub/email/API token storage in profile-like rows with a per-user secret abstraction.
- Mask secrets in API/CLI responses and redact logs/bug reports/replay bundles.

Add unittest coverage for all security, tenant, consent, dry-run, audit, idempotency, secret masking and packaging boundaries. Run targeted unittest suites and then python dev.py validate. Update INIT-0151/0152/0153/0158 verification notes only with evidence.
```

### Pack 2 â€” Generic product behavior and product-facing CLI/API contract

Covers: `INIT-0154`, `INIT-0155`, `INIT-0156`.

Use this only after Pack 1 is green.

```markdown
PACK: COMMERCIAL-HARDENING-P2
ITEMS: INIT-0154, INIT-0155, INIT-0156
BRANCH: dev

Implement the generic product behavior and product-facing CLI/API contract.

1. Enforce profile-required behavior:
- In beta/commercial mode, block search, scoring, source discovery, company intelligence, reporting and workflow planning when the active TargetProfile is missing or incomplete.
- Return a clear PROFILE_REQUIRED style API/CLI error.
- Confine COMPATIBILITY_DEFAULT and Toulouse/AI/Data/DevOps assumptions to explicit dev/demo/test fixtures only.
- Pass active TargetProfile through scoring, crawlers, source packs, company intelligence, reporting and workflow planning.

2. Productize the CLI:
- Create a safe user-facing path: doctor, login/session/local-user selection, onboard, import-cv, profile inspect/update, search preview, run --dry-run, applications review, applications approve/send with explicit live flags, export.
- Move or alias stub/debug/proof/operator commands under dev/admin namespaces.
- Enforce the same auth, owner scoping, profile-required and live-action gates as the API.
- Standardize exit codes, JSON output and plain-language errors.

3. Standardize API contract:
- Add a consistent error envelope and codes for auth, authorization, profile-required, consent-required, quota exceeded, duplicate action, validation, unavailable dependency and internal failures.
- Add bounded pagination and deterministic ordering to user-facing list endpoints.
- Add idempotency keys or equivalent safeguards for create/send/apply/follow-up operations.
- Normalize long-running search/workflow/application actions as inspectable job/run resources with status, progress, result links and cancellation where applicable.

Add unittest coverage for non-tech/non-Toulouse profiles, CLI help/safe flow, blocked live CLI actions, JSON output, API error envelopes, pagination, idempotency and job lifecycle. Run targeted tests and python dev.py validate. Update INIT-0154/0155/0156 verification notes only with evidence.
```

### Pack 3 â€” Persistent runner, regression matrix and release gate

Covers: `INIT-0157`, `INIT-0159`, `INIT-0160`.

Use this only after Packs 1 and 2 are green.

```markdown
PACK: COMMERCIAL-HARDENING-P3
ITEMS: INIT-0157, INIT-0159, INIT-0160
BRANCH: dev

Implement the persistent multi-user workflow runner semantics, commercial regression matrix and final readiness gate.

1. Persistent runner:
- Persist workflow_runs and workflow_steps with user_id/workspace_id, mode, limits, consent snapshot, status, progress, timestamps, errors and artifact links.
- Implement local-first queue/runner semantics that can later migrate to a real worker queue.
- Add per-user concurrency and budget controls.
- Make cancel/retry/resume honest and tested.
- Ensure every live/action step passes through the central consent/quota/audit gate.
- Expose status through API and CLI using the standardized API contract.

2. Regression matrix:
- Create a commercial regression matrix covering historical tech/Toulouse plus non-tech local, office/admin, healthcare, construction/building, teaching, student job, career change, international remote and low-experience profiles.
- Cover account/session, onboarding, CV import, profile-required search, source discovery, scoring, application draft, dry-run, live approval gate, export and workflow status.
- Add negative tests for no auth, wrong tenant, missing consent, over quota, duplicate send, missing config, invalid token, unsafe WebSocket and secret leakage.

3. Readiness gate:
- Create a commercial readiness checklist and report.
- Verify auth, tenant isolation, dry-run default, consent/live gates, profile-required generic behavior, product CLI, API contract, workflow persistence, secrets/packaging hygiene and regression matrix.
- If any P0 gate fails, keep EVO-MASTER explicitly marked NOT COMMERCIAL READY.

Use unittest. Do not perform live sending in tests. Run targeted tests and python dev.py validate. Update INIT-0157/0159/0160 and EVO-MASTER only with evidence.
```

## Emergency fallback sequence

If Codex struggles with a prompt pack, use the standalone prompts in this order:

1. `INIT-0151-A`
2. `INIT-0152-A`
3. `INIT-0153-A`
4. `INIT-0158-A`
5. `INIT-0154-A`
6. `INIT-0155-A`
7. `INIT-0156-A`
8. `INIT-0157-A`
9. `INIT-0159-A`
10. `INIT-0160-A`

This is slower, but safer. Do not let Codex rewrite unrelated systems to compensate for a failed broad edit.
