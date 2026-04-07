# EVO-0002 - Event Bus interne

## Metadata
- Status: IN REVIEW
- Phase: 0
- Branch: feature/evo-0002-event-bus
- Related docs: docs/evolution/02_target_architecture.md

## Scope
- Creer `src/app/server/services/__init__.py`, `event_bus.py`
- Creer `src/app/server/websocket/__init__.py`, `events.py` (types d'evenements)
- Pub/sub asyncio : `subscribe(channel, callback)`, `emit(event_type, data)`, `unsubscribe()`
- `EventType` enum avec tous les types definis dans `docs/evolution/02_target_architecture.md`
- Integration minimale du `EventBus` dans l'etat FastAPI
- Tests unitaires : `tests/test_event_bus.py`

## Acceptance criteria
- [x] EventBus supporte subscribe/emit/unsubscribe
- [x] EventType enum couvre workflow, discovery, intelligence, applications
- [x] Tests asyncio passent
- [x] `python dev.py validate` vert
- [ ] Commit et pousse

## Prompt slices
- A: creer `app.server.websocket.events` avec l'enum complet et un routage explicite vers les canaux temps reel
- B: creer `app.server.services.event_bus` avec pub/sub asyncio simple et integration minimale dans l'etat FastAPI
- C: ajouter `tests/test_event_bus.py`, rerun les tests cibles puis `dev.py validate`, mettre a jour le tracking, commit et push

## Work log
### Session 2026-04-07
- Creation de `app.server.websocket.events` avec `EventType`, `EventChannel` et `event_channel_for_type()`
- Creation de `app.server.services.event_bus` avec `subscribe()`, `unsubscribe()`, `emit()` et `EventMessage`
- Integration minimale du `EventBus` dans `app.state` via `bootstrap_app_state()` et ajout du getter `get_event_bus()`
- Ajout de `tests/test_event_bus.py` pour couvrir emission, desabonnement, multisubscribe, mapping des evenements et wiring FastAPI
- Validation ciblee et validation depot complete executees avec succes

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_event_bus -v` : OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v` : OK
- `.\.venv\Scripts\python.exe dev.py validate` : OK
- En attente du commit, push et du run GitHub Actions sur le `HEAD` de `feature/evo-0002-event-bus`
