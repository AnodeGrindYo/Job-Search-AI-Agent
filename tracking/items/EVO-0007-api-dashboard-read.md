# EVO-0007 — API Dashboard + Analytics (read)

## Metadata
- Status: PLANNED
- Phase: 1
- Branch: —
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/dashboard` — stats globales + dernier cycle
- `GET /api/v1/analytics/funnel` — funnel candidatures par status
- `GET /api/v1/analytics/sources` — rendement par source
- `GET /api/v1/analytics/discovery` — stats découverte par jour
- `GET /api/v1/analytics/pipeline` — temps moyen par étape
- Route files : `src/app/server/routes/dashboard.py`, `analytics.py`
- Tests : `tests/test_server_dashboard.py`

## Acceptance criteria
- [ ] Dashboard retourne counts, deltas, last_cycle, worker_status
- [ ] Analytics funnel retourne distribution par status
- [ ] Tests passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log

## Verification notes
