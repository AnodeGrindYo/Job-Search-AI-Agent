# EVO-0091 - Game state snapshot API

## Metadata
- Status: PLANNED
- Phase: 17
- Branch: feature/evo-0091-game-state-snapshot-api
- Depends on: EVO-0090
- Related docs: tracking/items/EVO-MASTER.md

## Context

Godot needs one stable read endpoint for the first room/building loop. It should not assemble the player's state by calling many backend/admin endpoints directly.

## Scope

Add a game-facing snapshot endpoint:

- `GET /api/v1/game/state`

The response should be JSON-serializable and intentionally small. Suggested top-level shape:

- `player`
- `building`
- `workflow`
- `opportunities`
- `applications`
- `sources`
- `notifications`
- `degraded`

The snapshot maps real backend state to game-readable concepts without inventing fake progress. Example mappings:

- profile completeness -> player readiness
- active workflow status -> building machine state
- sources coverage -> scanner/radar status
- qualified openings -> quest board
- generated applications/drafts -> forge output
- sent/followup/responded applications -> campaign/journal state

## Out of scope
- WebSocket events.
- Starting or stopping workflows.
- Godot client code.
- Decorative narrative text beyond stable keys and status labels.

## Prompt executable

```markdown
ITEM : EVO-0091 - Game state snapshot API
BRANCHE AUTORISEE : feature/evo-0091-game-state-snapshot-api

OBJECTIF : Ajouter `GET /api/v1/game/state`, un snapshot stable et compact pour le futur client Godot.

INSPECTION OBLIGATOIRE :
- Lire les routes dashboard/profile/workflow/openings/applications/sources existantes.
- Lire les helpers de persistance utilisés par ces routes.
- Lire tests/test_server_*.py pour les conventions API.

SCOPE BORNE :
1. Ajouter un module `src/app/server/routes/game.py`.
2. Ajouter `GET /api/v1/game/state`.
3. Construire le payload depuis la DB locale et les services existants.
4. Ne pas déclencher de workflow ni d'action externe.
5. Ajouter tests unittest côté serveur.

VALIDATION :
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_state -v`
- `.\.venv\Scripts\python.exe dev.py validate`
- Commit + push.
```

## Acceptance criteria
- [ ] `GET /api/v1/game/state` exists.
- [ ] Payload exposes real state only, with no fake gameplay progress.
- [ ] Empty/degraded local state is represented explicitly.
- [ ] Tests cover empty DB, populated DB, running workflow, and missing optional data.
- [ ] `python dev.py validate` passes.

## Follow-up notes
- This endpoint is the first target for a Godot vertical slice.
