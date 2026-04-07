# EVO-0003 — API Companies (read)

## Metadata
- Status: PLANNED
- Phase: 1
- Branch: —
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/companies` — liste paginée (search, min_score, has_intelligence, sort, order, limit, offset)
- `GET /api/v1/companies/:id` — détail entreprise
- `GET /api/v1/companies/:id/intelligence` — fiche intelligence LLM
- `GET /api/v1/companies/:id/openings` — offres de l'entreprise
- `GET /api/v1/companies/:id/applications` — candidatures
- Route file : `src/app/server/routes/companies.py`
- Tests : `tests/test_server_companies.py` avec DB in-memory

## Acceptance criteria
- [ ] 5 endpoints fonctionnels
- [ ] Pagination correcte (limit/offset/total dans réponse)
- [ ] Filtres search et min_score fonctionnels
- [ ] Tests passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log

## Verification notes
