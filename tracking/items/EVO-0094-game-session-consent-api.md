# EVO-0094 - Game session and consent API

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0091, EVO-0092
- Related docs: tracking/items/EVO-MASTER.md
- Commit: a1c4cd2

## Context

A packaged game that operates on real job-search data needs explicit local consent and readable automation state. This is especially important before any Steam-facing distribution work.

## Scope

Add or consolidate game-facing endpoints for local game session and consent state:

- `GET /api/v1/game/session`
- `PUT /api/v1/game/session`
- `GET /api/v1/game/consent`
- `PUT /api/v1/game/consent`

The API should expose:

- first-launch status
- demo mode vs real mode
- automation permissions
- send permission state
- local data directory visibility
- safe reset of game-only preferences, not core DB data

## Out of scope
- Steam account integration.
- Cloud saves.
- Deleting user job-search data.
- Bypassing existing application send safeguards.

## Prompt executable

```markdown
ITEM : EVO-0094 - Game session and consent API
BRANCHE AUTORISEE : dev

OBJECTIF : Ajouter l'état de session/consentement nécessaire pour un client jeu packagé local-first.

INSPECTION OBLIGATOIRE :
- Lire routes/settings.py, routes/onboarding.py, routes/applications.py send.
- Lire les conventions de stockage local existantes.

SCOPE BORNE :
1. Définir où persister les préférences de session jeu.
2. Ajouter endpoints session/consent sous `/api/v1/game`.
3. Ne pas modifier les données métier sans demande explicite.
4. Ajouter tests unittest.

VALIDATION :
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_session -v`
- `.\.venv\Scripts\python.exe dev.py validate`
- Commit + push.
```

## Acceptance criteria
- [x] Game session endpoint exists.
- [x] Consent endpoint exists.
- [x] Demo/real mode is explicit.
- [x] Send permission cannot be silently enabled by unrelated commands.
- [x] Tests cover default, update, persistence, and invalid payloads.
- [x] `python dev.py validate` passes.

## Verification notes
- Added `GET /api/v1/game/session` and `PUT /api/v1/game/session`.
- Added `GET /api/v1/game/consent` and `PUT /api/v1/game/consent`.
- Game-only preferences persist in `runtime_config.paths.data_dir / "game_preferences.json"`; reset only rewrites these preferences and does not delete or mutate the SQLite database.
- Session state exposes `first_launch`, explicit `demo`/`real` mode booleans, consent summary, and local data directory visibility.
- Consent state defaults to all permissions disabled. `send_permission=true` is rejected unless `automation_permission=true`, and disabling automation also disables send permission.
- Existing game commands do not alter send permission.
- Added `tests/test_server_game_session.py` with 14 tests covering defaults, updates, persistence, reset, invalid payloads, and command isolation.
- Validation:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_session -v`: 14 tests OK.
  - `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_state tests.test_server_game_commands tests.test_server_game_websocket tests.test_server_game_session -v`: 81 tests OK.
  - First `.\.venv\Scripts\python.exe dev.py validate` attempt timed out after 20 minutes without usable result.
  - Relaunched `.\.venv\Scripts\python.exe dev.py validate`: tracking/governance OK, UI build OK, smoke OK, 2585 tests OK, 9 skipped.

## Follow-up notes
- This item prepares packaging trust boundaries without implementing packaging.
