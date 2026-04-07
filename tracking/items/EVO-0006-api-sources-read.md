# EVO-0006 — API Sources + Candidates (read)

## Metadata
- Status: PLANNED
- Phase: 1
- Branch: —
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/sources` — liste sources (source_type, status, access_mode)
- `GET /api/v1/sources/:id` — détail source + yield
- `GET /api/v1/candidates` — liste candidats (is_promotable, source_type, rejected, promoted)
- `GET /api/v1/candidates/:id` — détail candidat
- Route file : `src/app/server/routes/sources.py`
- Tests : `tests/test_server_sources.py`

## Acceptance criteria
- [ ] 4 endpoints fonctionnels
- [ ] Filtres sources par type et status
- [ ] Filtres candidats par promotabilité
- [ ] Tests passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log

## Verification notes
