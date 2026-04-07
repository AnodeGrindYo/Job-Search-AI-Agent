# EVO-0001 - FastAPI skeleton + commande serve

## Metadata
- Status: DONE
- Phase: 0
- Branch: feature/evo-0001-fastapi-skeleton
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md

## Scope
- Creer `src/app/server/__init__.py`, `app.py`, `config.py`, `dependencies.py`
- Creer `src/app/server/routes/__init__.py`, `health.py`
- Creer `src/app/cli/serve.py` avec sous-commande `fastjobcrawler serve`
- Enregistrer la sous-commande dans le CLI principal
- `GET /api/v1/health` -> `{"status": "ok"}`
- Ajouter `fastapi>=0.115`, `uvicorn[standard]>=0.34` a `pyproject.toml`
- Tests unitaires : `tests/test_server_health.py`

## Acceptance criteria
- [x] `src/app/server/app.py` contient `create_app()` factory
- [x] `fastjobcrawler serve` lance le serveur sur port 8420
- [x] `GET /api/v1/health` retourne `{"status": "ok"}` avec 200
- [x] Tests unitaires passent
- [x] `python dev.py validate` vert
- [x] Commit et pousse

## Prompt slices
- A: ajouter les dependances serveur, creer le package `app.server`, creer la route health et la commande `serve`
- B: ajouter la couverture `unittest` pour la factory, la route health et le wiring CLI
- C: executer `dev.py install`, tests cibles, `dev.py validate`, mettre a jour le tracking, commit et push

## Work log
### Session 2026-04-07
- Ajout de `fastapi` et `uvicorn[standard]` dans `pyproject.toml`
- Creation de `app.server` avec `create_app()`, configuration serveur minimale et dependances d'etat d'application
- Creation de la route `GET /api/v1/health`
- Ajout de `app.cli.serve` et enregistrement de la sous-commande `fastjobcrawler serve`
- Ajout du fichier `tests/test_server_health.py`
- Reinstallation locale via `.\.venv\Scripts\python.exe dev.py install`
- Validation ciblee puis validation depot complete executees avec succes

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v` : OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_cli.CliTests.test_cli_config_show_outputs_resolved_config -v` : OK
- `.\.venv\Scripts\python.exe dev.py validate` : OK
- `fastjobcrawler serve` est cable dans la CLI avec `--host` et `--port`
- Commit principal : `6a4edaf`
- GitHub Actions CI run `#99` : OK
