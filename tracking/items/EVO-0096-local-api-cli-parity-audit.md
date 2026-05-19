# EVO-0096 - Local API and CLI parity audit

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0090
- Related docs: tracking/items/EVO-MASTER.md, docs/commands.md

## Context

The future packaged Godot game should not call the CLI directly. The local backend should expose meaningful CLI capabilities through a local/admin API where appropriate. However, the game client should consume a smaller `game/*` facade rather than every admin route.

This item audits CLI/API parity and creates concrete gap items. It does not implement all missing endpoints in one step.

## Scope

### Inventory
- Enumerate CLI command groups from `src/app/cli/main.py`.
- Map each command to:
  - existing API endpoint,
  - intentionally CLI-only local maintenance command,
  - or missing local/admin API gap.

### Classification
- Mark commands as:
  - `game-facing needed`
  - `admin/local API needed`
  - `CLI-only acceptable`
  - `unsafe without explicit consent`

### Output
- Add a parity matrix to this item or a small companion doc.
- Create bounded follow-up items for missing API routes.
- Ensure `EVO-0091` only depends on the game-facing subset, not on exposing every CLI command directly to Godot.

## Out of scope
- Implementing every missing endpoint.
- Godot code.
- Real application sending beyond existing safeguards.
- Removing CLI commands.

## Prompt executable

```markdown
CONTEXTE : Tu travailles sur FastJobCrawler. Lis AGENTS.md, docs/architecture.md, docs/testing_conventions.md, docs/git_workflow.md et docs/development.md avant toute action.

ITEM : EVO-0096 - Local API and CLI parity audit
BRANCHE AUTORISEE : dev

OBJECTIF : Auditer la parité entre les fonctionnalités CLI et l'API locale. Toutes les fonctionnalités CLI significatives doivent être soit exposées par API locale/admin, soit explicitement classées CLI-only avec justification, soit transformées en gaps de tracking.

INSPECTION OBLIGATOIRE :
- Lire src/app/cli/main.py.
- Lire src/app/server/routes/__init__.py et tous les modules routes pertinents.
- Lire docs/commands.md.
- Lire tracking/items/EVO-0090-game-api-bridge-contract.md.

SCOPE BORNE :
1. Produire une matrice CLI -> API.
2. Classer chaque commande : game-facing needed, admin/local API needed, CLI-only acceptable, unsafe without explicit consent.
3. Créer des items de tracking pour les gaps API réellement nécessaires.
4. Ne pas implémenter les endpoints manquants dans cet item.
5. Ne pas exposer directement toute la surface admin à Godot.

VALIDATION :
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`
- `.\.venv\Scripts\python.exe dev.py validate` si des fichiers hors tracking sont modifiés.
- Commit + push obligatoires.
```

## Acceptance criteria
- [x] CLI command groups are inventoried.
- [x] Each meaningful CLI capability is mapped to API/exemption/gap.
- [x] Unsafe operations are explicitly consent-gated.
- [x] Follow-up API gap items are created.
- [x] EVO-MASTER points to the next executable item.
- [x] Tracking governance validation passes.

## Inspection result

Source of truth inspected:

- `src/app/cli/main.py` via `build_parser()` command tree.
- `docs/commands.md`.
- FastAPI route tree from `create_app().routes`.
- `tracking/items/EVO-0090-game-api-bridge-contract.md`.

Current CLI inventory contains 67 executable commands across these groups:

- host/runtime: `serve`, `config`, `db`
- business entities: `applications`, `companies`, `openings`
- acquisition: `sources`, `crawl`
- orchestration: `workflow`
- projections and artifacts: `reporting`, Sheets exports, CSV/JSON/PDF/screenshot exports
- enrichment: `github-skills`, `profile`

Current HTTP API already exposes the core local object surface:

- health/settings/profile/qualification
- applications, companies, openings
- CV, forms, interview, learning
- GitHub skills
- sources/candidates and basic source crawl
- workflow status/control/runs
- onboarding and followup

## Parity Matrix

| CLI area | Representative commands | API parity | Classification | Gap |
| --- | --- | --- | --- | --- |
| Host/runtime | `serve` | CLI starts the local host; API cannot start itself | CLI-only acceptable | none |
| Config/database | `config show`, `db init` | `GET /settings` and `/health` cover read/readiness, bootstrap remains local | CLI-only acceptable | none |
| Applications CRUD | `upsert`, `list`, `inspect`, `update`, `create-from-*` | `/applications` covers create/list/read/update; `/applications/{id}/send` and `/followup` cover guarded actions | game-facing needed for subset; admin/local API covered | none |
| Applications exports/projections | `export`, `export-sheets`, `sync-sheet`, `shortlist-export`, `mark-status-and-sync` | no file export or Sheets projection API | admin/local API needed; Sheets write unsafe without explicit consent | EVO-0097 |
| Openings read | `list`, `inspect` | `/openings`, `/openings/{id}` | game-facing needed for quest board; covered | none |
| Openings exports/projections | `export`, `export-sheets`, `sync-sheet` | no file export or Sheets projection API | admin/local API needed; Sheets write unsafe without explicit consent | EVO-0097 |
| Companies read/update | `list`, `inspect`, `update` | `/companies`, `/companies/{id}`, `PUT /companies/{id}` | game-facing read subset; admin/local update covered | none |
| Companies ingestion/enrichment | `upsert`, `import-csv`, `sync-from-openings`, `build-intelligence`, `harvest-intelligence` | partial: `/companies/{id}/recrawl`, `/companies/{id}/intelligence`; no batch/import/build API | admin/local API needed; network harvest needs consent | EVO-0099 |
| Companies projections | `sync-sheet`, `shortlist-export` | no projection/export API | admin/local API needed; Sheets write unsafe without explicit consent | EVO-0097 |
| Sources registry read/write | `seed`, `list`, `inspect`, planning override commands | partial: `/sources`, `/sources/{id}`, `POST/PUT/PATCH`, planning `PUT/DELETE` | admin/local API needed; game-facing scanner subset | EVO-0098 for missing seed/readiness/report |
| Source candidates | `discover-candidates`, `list-candidates`, `inspect-candidate`, `promote-candidate(s)` | partial: candidate list/read/review/promote/bulk-promote; discovery run missing | admin/local API needed; bulk promotion consent-gated | EVO-0098 |
| Source discovery/coverage | `catalog-summary`, `coverage-report`, `discover-active`, `harvest-discovery`, `expand-registry` | analytics partial only; no command API | admin/local API needed; network discovery consent-gated | EVO-0098 |
| Crawl execution | `execute-crawl4ai`, `run` | partial: `/sources/{id}/crawl`, `/workflow/start`; no selected multi-source crawl run API | admin/local API needed; crawl network consent-gated | EVO-0098 |
| Crawl planning stubs | `run-stub`, `task-requests`, `dispatch-stub`, `sources select`, `sources prepare-run` | no HTTP equivalent | CLI-only acceptable for development/inspection unless promoted to tooling UI | none |
| Workflow status/control | `list-runs`, `inspect-run`, `run-continuously`, `stop-worker`, `autopilot`, `stop-autopilot` | `/workflow/status`, `/start`, `/stop`, `/pause`, `/resume`, `/step`, `/runs` | game-facing status subset; admin/local API mostly covered | EVO-0100 for budget/plan parity |
| Workflow composites | `refresh-to-sheets`, `company-to-sheet`, `opening-to-sheet`, `build-proof-tracker`, `recurring-proof-run` | no composite API equivalent | admin/local API needed; Sheets/write/send actions consent-gated | EVO-0100 |
| Letter/PDF/email artifacts | `generate-letters`, `convert-letters-pdf`, `screenshot-emails` | partial: `/cv/generate`, `/cv/documents/{id}/pdf`, application letter route; screenshot artifact missing | admin/local API needed; screenshot/export local artifact only | EVO-0100 |
| Reporting | `master-tracker-export`, `master-tracker-sync-sheet`, `build-proof-pack`, `init-sheet` | no reporting/proof-pack API | admin/local API needed; Sheets write unsafe without explicit consent | EVO-0097 |
| GitHub skills | `extract`, `show`, `sync-profile` | `/github/extract`, `/github/skills`, `/github/repos`, `/github/token`; profile can store username | admin/local API covered; token/extract consent-gated | none |
| Profile enrichment | `import-cv`, `enrich-skills`, `research-diplomas` | partial: `/profile`, `/cv/profile`, onboarding; no CV file import, interactive skills, diploma research API | admin/local API needed; LLM/network consent-gated | EVO-0099 |

## Classification Summary

- `game-facing needed`: health/readiness, profile readiness, sources/crawl status, source candidates/opportunities, openings, companies, applications, CV/letter draft state, workflow run journal, safe followup/application state. This remains the EVO-0091 to EVO-0095 facade, not raw admin API.
- `admin/local API needed`: exports/projections, source discovery/crawl orchestration, company intelligence harvest/build, profile enrichment/import, workflow composite operations, proof-pack/reporting operations.
- `CLI-only acceptable`: local host startup, DB bootstrap, config display beyond `/settings`, deterministic crawl stubs and planning payload inspection commands.
- `unsafe without explicit consent`: Google Sheets writes, network crawl/discovery/harvest, GitHub token/extract, LLM enrichment/generation, real application send/followup, bulk promotion, file/proof-pack exports that may include personal data.

## Follow-up gap items

- `EVO-0097`: local reporting/export/projection API parity.
- `EVO-0098`: local sources/crawl/discovery API parity.
- `EVO-0099`: local company intelligence and profile enrichment API parity.
- `EVO-0100`: local workflow composite and artifact API parity.

These are admin/local API gap items. They are not prerequisites for the first `game/*` facade if EVO-0091 only uses existing safe read surfaces plus explicitly scoped game state aggregation.

## Work log

- 2026-05-19: inventoried CLI command tree from `build_parser()`; 67 executable commands found.
- 2026-05-19: inventoried FastAPI route tree from `create_app().routes`.
- 2026-05-19: classified CLI parity by business capability, consent risk, and game-facing relevance.
- 2026-05-19: created follow-up gaps EVO-0097 through EVO-0100.
- 2026-05-19: audit committed as `fafee00`.

## Verification notes

- 2026-05-19: `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py` -> OK.
- Full `dev.py validate` not required for this item if only tracking files are changed.

## Follow-up notes
- This item answers the product requirement: API parity with CLI capabilities, without making the Godot client an admin console.
