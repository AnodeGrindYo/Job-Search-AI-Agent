# EVO-0004 — API Openings (read)

## Metadata
- Status: PLANNED
- Phase: 1
- Branch: —
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/openings` — liste paginée (company_id, remote_type, contract_type, min_relevance, status, search, sort, order)
- `GET /api/v1/openings/:id` — détail offre
- Route file : `src/app/server/routes/openings.py`
- Tests : `tests/test_server_openings.py`

## Acceptance criteria
- [ ] 2 endpoints fonctionnels
- [ ] Filtres company_id et remote_type fonctionnels
- [ ] Tests passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log

## Verification notes
