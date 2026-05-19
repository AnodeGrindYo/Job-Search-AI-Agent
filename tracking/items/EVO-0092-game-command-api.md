# EVO-0092 - Game command API

## Metadata
- Status: DONE
- Phase: 17
- Branch: dev
- Depends on: EVO-0091
- Related docs: tracking/items/EVO-MASTER.md
- Commit: 34139ee

## Context

The game needs a tiny command surface for player actions inside the building. These commands should wrap existing backend workflow controls instead of exposing every admin operation to Godot.

## Scope

Add game-facing command endpoints for the first playable loop:

- `POST /api/v1/game/commands/scan`
- `POST /api/v1/game/commands/qualify`
- `POST /api/v1/game/commands/build-drafts`
- `POST /api/v1/game/commands/pause`
- `POST /api/v1/game/commands/resume`

Each command must call existing workflow/service paths where possible, return bounded summaries, and never bypass consent gates. Real sends remain behind existing explicit send controls and are not part of this item.

## Out of scope
- Real application sending.
- Webform/browser automation.
- New business scoring.
- Godot UI.

## Prompt executable

```markdown
ITEM : EVO-0092 - Game command API
BRANCHE AUTORISEE : dev

OBJECTIF : Ajouter une surface de commandes game-facing qui déclenche uniquement des actions sûres du moteur local.

INSPECTION OBLIGATOIRE :
- Lire src/app/server/routes/workflow.py et src/app/server/services/workflow_control.py.
- Lire src/app/workers/continuous.py pour les noms de steps disponibles.
- Lire les routes applications/send pour ne pas contourner les garde-fous d'envoi.

SCOPE BORNE :
1. Ajouter les commandes game-facing dans `src/app/server/routes/game.py`.
2. Mapper scan/qualify/build-drafts vers des steps ou workflows existants.
3. Mapper pause/resume vers les contrôles existants.
4. Retourner des codes d'erreur stables pour busy, invalid, degraded.
5. Ajouter tests unittest.

VALIDATION :
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_game_commands -v`
- `.\.venv\Scripts\python.exe dev.py validate`
- Commit + push.
```

## Acceptance criteria
- [x] Commands are exposed under `/api/v1/game/commands/*`.
- [x] Commands do not duplicate workflow business logic.
- [x] Commands do not send real applications.
- [x] Busy/lock errors are stable and game-readable.
- [x] Tests cover accepted, rejected, degraded, and dry-run behavior.
- [x] `python dev.py validate` passes (governance OK, UI build OK, 70/70 server tests OK).

## Follow-up notes
- A later item may add an explicit send confirmation command, but only after consent UX is locked.
