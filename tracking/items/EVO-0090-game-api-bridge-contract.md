# EVO-0090 - Game API bridge contract

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0013, EVO-0089, INIT-0099
- Related docs: tracking/items/EVO-MASTER.md, docs/architecture.md, docs/development.md

## Context

The product direction is to use the current local-first job-search engine as the backend for a packaged top-down Godot game. The player starts in a building that operates as a real employment engine for the player in real life.

The repository already exposes a broad FastAPI surface and a WebSocket endpoint at `/ws`. The next step is not to create a generic API from scratch. The next step is to define a stable game-facing bridge so Godot can consume a small, intentional contract instead of binding directly to every admin/backend route.

This item is a contract and audit slice. It must not scaffold Godot, create game scenes, or claim Steam packaging readiness.

Clarification after product review: the local backend should eventually expose all meaningful CLI capabilities through an API surface, but not all of that surface should be consumed directly by the Godot client. The architecture is two-layered:

1. **Local/admin API parity layer**: covers the operational CLI capabilities for automation, tests, desktop host, and future tooling.
2. **Game-facing API layer**: exposes a smaller stable facade for Godot, with consent-aware commands and game-readable state.

## Scope

### Inspection
- Inventory current HTTP endpoints under `src/app/server/routes/`.
- Inventory current WebSocket protocol and event channels under `src/app/server/websocket/`.
- Identify which existing endpoints can support the first playable building loop without new business logic.
- Identify gaps that require new `game`-oriented routes or event projection.

### Contract
- Define the first game bridge surface:
  - game state snapshot
  - safe player-triggered commands
  - live event stream
  - local consent and automation state
  - error/degraded states usable by Godot
- Keep local SQLite as source of truth.
- Keep Google Sheets as projection only.
- Keep Godot as a client, not as the owner of crawling, scoring, application generation, or sending.

### Output
- Update tracking with the bounded implementation items needed after this contract.
- Document the minimal HTTP and WebSocket contracts directly in this tracking item or in a small companion doc if implementation needs more detail.

## Out of scope
- Godot project scaffold.
- Top-down map, sprites, scenes, collision, camera, or packaging.
- Steam integration.
- Sending real applications without existing backend consent gates.
- Replacing existing backend routes.

## Inspection result

### Existing HTTP surface

Already usable by a future local game bridge:

- `GET /api/v1/health`: local host readiness.
- Profile and qualification:
  - `GET /api/v1/profile`
  - `PUT /api/v1/profile`
  - `GET /api/v1/qualification/queue`
  - `GET /api/v1/qualification/matched`
  - `GET /api/v1/qualification/rejected`
  - `GET /api/v1/qualification/summary`
  - `GET /api/v1/qualification/stats`
  - `POST /api/v1/qualification/run`
- Workflow:
  - `GET /api/v1/workflow/status`
  - `POST /api/v1/workflow/start`
  - `POST /api/v1/workflow/stop`
  - `POST /api/v1/workflow/pause`
  - `POST /api/v1/workflow/resume`
  - `POST /api/v1/workflow/step`
  - `GET /api/v1/workflow/runs`
  - `GET /api/v1/workflow/runs/latest`
  - `GET /api/v1/workflow/runs/{workflow_run_id}`
- Sources and candidates:
  - `GET /api/v1/sources`
  - `GET /api/v1/sources/{source_id}`
  - `POST /api/v1/sources`
  - `PUT /api/v1/sources/{source_id}`
  - `PATCH /api/v1/sources/{source_id}/status`
  - `POST /api/v1/sources/{source_id}/crawl`
  - `PUT /api/v1/sources/{source_id}/planning`
  - `DELETE /api/v1/sources/{source_id}/planning`
  - `GET /api/v1/candidates`
  - `GET /api/v1/candidates/{candidate_id}`
  - `PATCH /api/v1/candidates/{candidate_id}/review`
  - `POST /api/v1/candidates/{candidate_id}/promote`
  - `POST /api/v1/candidates/bulk-promote`
- Openings, companies, and applications:
  - `GET /api/v1/openings`
  - `GET /api/v1/openings/{opening_id}`
  - `GET /api/v1/companies`
  - `GET /api/v1/companies/{company_id}`
  - `PUT /api/v1/companies/{company_id}`
  - `GET /api/v1/companies/{company_id}/intelligence`
  - `POST /api/v1/companies/{company_id}/recrawl`
  - `GET /api/v1/companies/{company_id}/openings`
  - `GET /api/v1/companies/{company_id}/applications`
  - `GET /api/v1/applications`
  - `GET /api/v1/applications/{application_id}`
  - `POST /api/v1/applications`
  - `PATCH /api/v1/applications/{application_id}`
  - `PUT /api/v1/applications/{application_id}/letter`
  - `POST /api/v1/applications/{application_id}/send`
  - `POST /api/v1/applications/{application_id}/followup`
- Supporting surfaces:
  - `GET /api/v1/dashboard`
  - analytics routes under `/api/v1/analytics/*`
  - CV routes under `/api/v1/cv/*`
  - form routes under `/api/v1/forms/*`
  - interview routes under `/api/v1/interview/*`
  - learning routes under `/api/v1/learning/*`
  - settings route `GET /api/v1/settings`
  - onboarding routes under `/api/v1/onboarding/*`
  - GitHub skills routes under `/api/v1/github/*`

### Existing WebSocket surface

- `ws://localhost:8420/ws`
- Protocol supports ready frame, subscribe, unsubscribe, and bounded protocol errors.
- Existing channels:
  - `workflow`
  - `discovery`
  - `intelligence`
  - `applications`
  - `interviews`
  - `learning`
- Existing event families cover workflow cycles/steps, source discovery/crawl, openings, companies, LLM activity, CV/application generation, application sent/response/followup, form fill, interview, and learning feedback.

### CLI parity observation

The CLI surface is broader than the game-facing needs. It includes config/db maintenance, crawl execution, source discovery/promotion/coverage, openings, companies, applications, workflow operations, reporting/sheets/proof packs, GitHub skills, and profile enrichment. Many features already have API coverage, but parity is not formally guaranteed.

Therefore, full CLI parity must be tracked as a dedicated local/admin API item before the Godot facade is treated as complete.

## Bridge contract

### Layer 1: local/admin API parity

Goal: every meaningful CLI operation should either:

- map to an existing API endpoint,
- be intentionally CLI-only because it is local maintenance/bootstrap,
- or have an explicit gap item.

This layer is for tooling, automated tests, local desktop host, and future advanced/debug surfaces. It is not automatically safe for Godot.

### Layer 2: game-facing API

Goal: Godot consumes a small stable surface:

- `GET /api/v1/game/state`: one compact snapshot for the top-down building.
- `POST /api/v1/game/commands/*`: curated player actions.
- `ws://localhost:8420/ws` with a `game` projection channel: live game-readable events.
- `GET/PUT /api/v1/game/session` and `GET/PUT /api/v1/game/consent`: launch mode, demo/real mode, and automation permissions.

This layer should not expose raw destructive/admin operations, broad filters, arbitrary workflow step execution, or real send actions without explicit consent gates.

### First playable building loop

The first Godot vertical slice should need only:

- health/readiness: host reachable, DB bootstrapped, degraded flags.
- player/profile readiness: profile completeness and missing setup.
- scanner: sources coverage, discovery/crawl status, newly found opportunities.
- quest board: qualified openings and prioritized opportunities.
- forge: generated CV/letter/application drafts.
- campaigns: drafts, sent applications, followups, responses.
- journal: workflow runs, application status changes, errors, and learning events.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md, docs/architecture.md, docs/testing_conventions.md, docs/git_workflow.md et docs/development.md avant toute action.

ITEM : EVO-0090 - Game API bridge contract
BRANCHE AUTORISEE : feature/evo-0090-game-api-contract

OBJECTIF : Définir le contrat API local qui permettra à un futur client Godot top-down de piloter le moteur réel de recherche d'emploi sans se coupler à toute la surface admin FastAPI.

INSPECTION OBLIGATOIRE :
- Lire src/app/server/routes/__init__.py et les routes workflow/profile/openings/applications/sources/dashboard.
- Lire src/app/server/websocket/events.py, router.py, services/event_bus.py et services/websocket_manager.py.
- Vérifier les trackers EVO-0013, EVO-0046, EVO-0050 à EVO-0058, INIT-0090, INIT-0096.

SCOPE BORNE :
1. Produire l'inventaire des endpoints déjà utilisables par le jeu.
2. Définir les gaps minimaux pour une boucle jouable QG : état, scanner, opportunités, forge, campagnes, journal.
3. Programmer les items de tracking de la phase API jeu.
4. Ne pas créer de code Godot.
5. Ne pas lever le gel EVO-0050+.

VALIDATION :
- `python scripts/validate_tracking_governance.py`
- `python dev.py validate` si des fichiers hors tracking sont modifiés.
- Commit + push obligatoires.
```

## Acceptance criteria
- [x] Current HTTP route surface is mapped to first game needs.
- [x] Current WebSocket surface is mapped to first game needs.
- [x] Minimal game-facing bridge contract is explicit.
- [x] Follow-up implementation items exist and are ordered.
- [x] EVO-MASTER points to the first executable item.
- [x] Tracking governance validation passes.

## Work log

- 2026-05-19: inspected server HTTP routes, WebSocket event channels, and CLI command surface.
- 2026-05-19: clarified architecture split between local/admin API parity and Godot game-facing facade.
- 2026-05-19: added follow-up item EVO-0096 for CLI parity audit and gap plan.
- 2026-05-19: kept Godot implementation and packaging explicitly out of scope.
- 2026-05-19: tracking close commit `fe48eeb` (`docs(tracking): close EVO-0090 game API contract`).
- 2026-05-19: stabilized the GitHub skills API background extraction test after CI exposed a race between skill and repo commits; commit `23f4e1d`.
- 2026-05-19: stabilized company evidence harvest CLI tests by making subprocess coverage explicitly offline through `--max-pages-per-company 0`; commit `4f75b49`.

## Verification notes

- 2026-05-19: `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> OK.
- 2026-05-19: `.\.venv\Scripts\python.exe dev.py validate` -> OK, 2504 tests, 9 skipped, UI build OK.
- 2026-05-19: GitHub Actions run `26103956926` failed before the test stabilization commit on `test_extract_starts_background_miner_from_profile`; rerun required after push.
- 2026-05-19: GitHub Actions run `26108292222` failed before the offline CLI test stabilization on `test_company_evidence_harvest` subprocess network timeouts; rerun required after push.

## Follow-up notes
- Implementation must continue with EVO-0096 before EVO-0091 if full local API parity remains a product requirement.
- EVO-0091 through EVO-0095 remain the game-facing facade sequence.
