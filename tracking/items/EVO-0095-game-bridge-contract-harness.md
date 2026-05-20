# EVO-0095 - Game bridge contract harness

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0091, EVO-0092, EVO-0093, EVO-0094
- Related docs: tracking/items/EVO-MASTER.md
- Commit: cdcc290

## Context

Before creating a Godot project, the repository needs a small contract harness that simulates what Godot will do: fetch state, send a command, subscribe to live events, and recover from degraded states.

## Scope

Add a repo-native test harness for the game bridge:

- HTTP snapshot read.
- HTTP command invocation.
- WebSocket subscription.
- Degraded/error state handling.
- Stable payload contract assertions.

This can be implemented as unittest server tests and/or a small internal test client. It must not create Godot files.

## Out of scope
- Godot project scaffold.
- Visual validation.
- Steam packaging.
- Browser automation.

## Prompt executable

```markdown
ITEM : EVO-0095 - Game bridge contract harness
BRANCHE AUTORISEE : dev

OBJECTIF : Ajouter une validation contractuelle qui simule le futur client Godot sans créer de projet Godot.

INSPECTION OBLIGATOIRE :
- Lire les tests des routes game ajoutées par EVO-0091 à EVO-0094.
- Lire tests/test_server_websocket.py.
- Lire dev.py validate pour ne pas contourner la validation repo-native.

SCOPE BORNE :
1. Ajouter un harness unittest qui appelle snapshot, commande, WebSocket.
2. Vérifier les champs stables et les erreurs game-readable.
3. Documenter le chemin de smoke test pour le futur client Godot.
4. Ne pas ajouter de dépendance externe lourde.

VALIDATION :
- `.\.venv\Scripts\python.exe -m unittest tests.test_game_bridge_contract -v`
- `.\.venv\Scripts\python.exe dev.py validate`
- Commit + push.
```

## Acceptance criteria
- [x] Harness covers snapshot + command + WebSocket.
- [x] Harness can run without Godot installed.
- [x] Stable payload keys are asserted.
- [x] Degraded state is covered.
- [x] `python dev.py validate` passes.

## Verification notes
- Added `tests/test_game_bridge_contract.py`.
- The harness documents and validates the future Godot smoke path:
  `GET /api/v1/game/session` -> `GET /api/v1/game/consent` -> `GET /api/v1/game/state` -> subscribe `/ws` channel `game` -> `POST /api/v1/game/commands/scan` -> consume game events.
- The harness uses FastAPI `TestClient` only; no Godot runtime, browser automation, Steam integration, or external network is required.
- Stable payload key assertions cover session, consent, state sections, accepted command responses, busy errors, step-failure errors, and consent errors.
- Degraded empty-runtime state is covered and remains game-readable.
- Validation:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_game_bridge_contract -v`: 7 tests OK.
  - `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_state tests.test_server_game_commands tests.test_server_game_websocket tests.test_server_game_session tests.test_game_bridge_contract -v`: 88 tests OK.

## Follow-up notes
- Successful closure of this item is the practical handoff point to revisit the Godot scaffold gate.
