# EVO-0008 — API Workflow (read)

## Metadata
- Status: PLANNED
- Phase: 1
- Branch: —
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/workflow/status` — statut courant du worker (running, pid, current step)
- `GET /api/v1/workflow/runs` — historique des cycles workflow
- `GET /api/v1/workflow/runs/:id` — détail d'un cycle avec étapes
- `GET /api/v1/workflow/runs/latest` — dernier cycle complet
- Route file : `src/app/server/routes/workflow.py`
- Tests : `tests/test_server_workflow.py`

## Acceptance criteria
- [ ] Status endpoint retourne running/stopped + metadata
- [ ] Runs list avec pagination
- [ ] Run detail inclut les steps ordonnées
- [ ] Tests passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log

## Verification notes
