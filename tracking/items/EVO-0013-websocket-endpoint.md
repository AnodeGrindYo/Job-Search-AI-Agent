# EVO-0013 - WebSocket endpoint

## Metadata
- Status: DONE
- Phase: 2
- Branch: feature/evo-0013-websocket-endpoint
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0002, EVO-0012
- Implementation commit: e69b04a
- Final CI run: 24157736255

## Scope
- `ws://localhost:8420/ws` - connexion WebSocket
- Manager de connexions multi-client avec souscriptions par canal
- Pont `EventBus -> WebSocket`
- Tests WebSocket cotes serveur
- Files: `src/app/server/websocket/`, `src/app/server/dependencies.py`, `src/app/server/app.py`
- Tests: `tests/test_server_websocket.py`

## Acceptance criteria
- [x] Le serveur expose `ws://localhost:8420/ws`
- [x] Un client peut se connecter et recevoir un message de preparation/ack
- [x] Un client peut s'abonner a un ou plusieurs canaux
- [x] Les evenements `EventBus` sont diffuses uniquement aux clients abonnes
- [x] Plusieurs clients peuvent coexister sans fuite de messages entre canaux
- [x] Les erreurs de protocole WebSocket restent bornees et inspectables
- [x] `tests.test_server_websocket` passe
- [x] `python dev.py validate` passe sur l'etat courant du depot
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect event bus et surface WebSocket cible, verrouiller le contrat
- B: implementer le manager multi-client, la route `/ws`, et les tests
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0013` on dedicated feature branch
- Confirmed `EventBus` already exists and maps event types to channels
- Confirmed no WebSocket route or manager exists yet in the server layer
- Added a server-side `WebSocketManager` with connection lifecycle, per-client subscriptions, and async-safe event fanout
- Added `/ws` protocol handling with ready frame, subscribe/unsubscribe messages, and bounded protocol errors
- Bridged `EventBus` to WebSocket delivery in `bootstrap_app_state()` by subscribing the manager to all event channels
- Added `tests.test_server_websocket` to cover ready handshake, subscriptions, filtered delivery, multi-client isolation, protocol errors, and disconnect cleanup

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_websocket -v` -> OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_event_bus -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` rerun after tracking close prep -> OK
- GitHub Actions CI run `24157736255` -> success on implementation commit `e69b04a`

## Follow-up notes
- Le live reporting detaille depuis le worker reste borne au pont `EventBus -> WebSocket` pour cet item
