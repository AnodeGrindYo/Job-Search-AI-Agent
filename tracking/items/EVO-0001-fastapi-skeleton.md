# EVO-0001 — FastAPI skeleton + commande serve

## Metadata
- Status: PLANNED
- Phase: 0
- Branch: —
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md

## Scope
- Créer `src/app/server/__init__.py`, `app.py`, `config.py`, `dependencies.py`
- Créer `src/app/server/routes/__init__.py`, `health.py`
- Créer `src/app/cli/serve.py` avec sous-commande `fastjobcrawler serve`
- Enregistrer la sous-commande dans le CLI principal
- `GET /api/v1/health` → `{"status": "ok"}`
- Ajouter `fastapi>=0.115`, `uvicorn[standard]>=0.34` à `pyproject.toml`
- Tests unitaires : `tests/test_server_health.py`

## Acceptance criteria
- [ ] `src/app/server/app.py` contient `create_app()` factory
- [ ] `fastjobcrawler serve` lance le serveur sur port 8420
- [ ] `GET /api/v1/health` retourne `{"status": "ok"}` avec 200
- [ ] Tests unitaires passent
- [ ] `python dev.py validate` vert
- [ ] Commité et poussé

## Work log
<!-- À remplir pendant l'implémentation -->

## Verification notes
<!-- À remplir après validation -->
