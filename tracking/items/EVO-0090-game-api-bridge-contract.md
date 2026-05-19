# EVO-0090 - Game API bridge contract

## Metadata
- Status: PLANNED
- Phase: 17
- Branch: feature/evo-0090-game-api-contract
- Depends on: EVO-0013, EVO-0089, INIT-0099
- Related docs: tracking/items/EVO-MASTER.md, docs/architecture.md, docs/development.md

## Context

The product direction is to use the current local-first job-search engine as the backend for a packaged top-down Godot game. The player starts in a building that operates as a real employment engine for the player in real life.

The repository already exposes a broad FastAPI surface and a WebSocket endpoint at `/ws`. The next step is not to create a generic API from scratch. The next step is to define a stable game-facing bridge so Godot can consume a small, intentional contract instead of binding directly to every admin/backend route.

This item is a contract and audit slice. It must not scaffold Godot, create game scenes, or claim Steam packaging readiness.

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
- [ ] Current HTTP route surface is mapped to first game needs.
- [ ] Current WebSocket surface is mapped to first game needs.
- [ ] Minimal game-facing bridge contract is explicit.
- [ ] Follow-up implementation items exist and are ordered.
- [ ] EVO-MASTER points to the first executable item.
- [ ] Tracking governance validation passes.

## Follow-up notes
- This item can close as tracking/design only.
- Implementation starts with EVO-0091.
