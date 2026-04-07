# EVO-0002 — Event Bus interne

## Metadata
- Status: PLANNED
- Phase: 0
- Branch: —
- Related docs: docs/evolution/02_target_architecture.md

## Scope
- Créer `src/app/server/services/__init__.py`, `event_bus.py`
- Créer `src/app/server/websocket/__init__.py`, `events.py` (types d'événements)
- Pub/sub asyncio : `subscribe(channel, callback)`, `emit(event_type, data)`, `unsubscribe()`
- `EventType` enum avec tous les types définis dans 02_target_architecture.md
- Tests unitaires : `tests/test_event_bus.py`

## Acceptance criteria
- [ ] EventBus supporte subscribe/emit/unsubscribe
- [ ] EventType enum couvre workflow, discovery, intelligence, applications
- [ ] Tests asyncio passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log

## Verification notes
