# EVO-0005 — API Applications (read)

## Metadata
- Status: PLANNED
- Phase: 1
- Branch: —
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/applications` — liste avec filtres (status, company_id, opening_id, sort, order)
- `GET /api/v1/applications/:id` — détail candidature
- Route file : `src/app/server/routes/applications.py`
- Tests : `tests/test_server_applications.py`

## Acceptance criteria
- [ ] 2 endpoints fonctionnels
- [ ] Filtre par status fonctionnel
- [ ] Tests passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log

## Verification notes
