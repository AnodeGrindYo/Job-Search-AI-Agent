# EVO-0094 - Game session and consent API

## Metadata
- Status: PLANNED
- Phase: 17
- Branch: feature/evo-0094-game-session-consent-api
- Depends on: EVO-0091, EVO-0092
- Related docs: tracking/items/EVO-MASTER.md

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
BRANCHE AUTORISEE : feature/evo-0094-game-session-consent-api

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
- [ ] Game session endpoint exists.
- [ ] Consent endpoint exists.
- [ ] Demo/real mode is explicit.
- [ ] Send permission cannot be silently enabled by unrelated commands.
- [ ] Tests cover default, update, persistence, and invalid payloads.
- [ ] `python dev.py validate` passes.

## Follow-up notes
- This item prepares packaging trust boundaries without implementing packaging.
