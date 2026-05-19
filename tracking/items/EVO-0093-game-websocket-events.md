# EVO-0093 - Game WebSocket events

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0091, EVO-0092
- Related docs: tracking/items/EVO-MASTER.md
- Commit: 6971616

## Context

The repository already has `/ws`, event channels, subscriptions, and an EventBus. Godot should receive stable game-facing events rather than raw backend internals for every animation or notification.

## Scope

Add a game-facing WebSocket projection:

- Add or document a `game` channel.
- Emit/translate stable event types for the first building loop:
  - `game.state.changed`
  - `game.scan.started`
  - `game.scan.completed`
  - `game.opportunity.found`
  - `game.draft.created`
  - `game.application.status_changed`
  - `game.machine.degraded`
- Keep payloads compact and stable.
- Preserve existing raw workflow/discovery/application channels.

## Out of scope
- Replacing `/ws`.
- High-frequency animation events.
- Godot client code.
- Network multiplayer.

## Prompt executable

```markdown
ITEM : EVO-0093 - Game WebSocket events
BRANCHE AUTORISEE : dev

OBJECTIF : Ajouter une projection WebSocket orientée jeu pour que Godot reçoive des événements stables et peu couplés aux détails backend.

INSPECTION OBLIGATOIRE :
- Lire src/app/server/websocket/events.py, router.py, services/event_bus.py, services/websocket_manager.py.
- Lire tests/test_server_websocket.py.
- Lire les endroits existants qui émettent déjà des événements.

SCOPE BORNE :
1. Ajouter le canal `game` si nécessaire.
2. Définir les types d'événements game-facing.
3. Émettre ou projeter les événements depuis les commandes/snapshots sans spam.
4. Tester les subscriptions WebSocket et le filtrage.

VALIDATION :
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_websocket tests.test_server_websocket -v`
- `.\.venv\Scripts\python.exe dev.py validate`
- Commit + push.
```

## Acceptance criteria
- [x] Game channel exists or is explicitly documented as a projection.
- [x] Godot-relevant event types are stable and tested.
- [x] Existing WebSocket channels remain compatible.
- [x] Tests cover subscription, filtering, and payload shape.
- [x] `python dev.py validate` passes.

## Verification notes
- Added `GAME = "game"` to `EventChannel` enum in `src/app/server/websocket/events.py`.
- Defined 7 stable game event types: `GAME_STATE_CHANGED`, `GAME_SCAN_STARTED`, `GAME_SCAN_COMPLETED`, `GAME_OPPORTUNITY_FOUND`, `GAME_DRAFT_CREATED`, `GAME_APPLICATION_STATUS_CHANGED`, `GAME_MACHINE_DEGRADED`.
- All 7 mapped to `EventChannel.GAME` in `EVENT_CHANNEL_BY_TYPE`.
- Emit calls added to all 5 command handlers (scan, qualify, build-drafts, pause, resume) in `src/app/server/routes/game.py`. No emission on busy/error paths.
- `tests/test_server_game_websocket.py`: 29 tests — subscription, event delivery, channel isolation, command-to-event emission.
- Validation: 70 tests OK, governance EXIT:0, UI build OK (commit 6971616, pushed to dev).

## Follow-up notes
- The game should use HTTP for commands and WebSocket only for live state changes.
