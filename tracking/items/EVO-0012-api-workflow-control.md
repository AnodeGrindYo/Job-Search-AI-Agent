# EVO-0012 - API Workflow control

## Metadata
- Status: DONE
- Phase: 2
- Branch: feature/evo-0012-workflow-control
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0008

## Scope
- `POST /api/v1/workflow/start` - demarrer l'autopilot via un thread borne
- `POST /api/v1/workflow/stop` - demander un arret gracieux
- `POST /api/v1/workflow/step` - executer une seule etape ciblee
- Service de controle workflow cote serveur avec thread management minimal
- Route file: `src/app/server/routes/workflow.py`
- Service files: `src/app/server/services/`
- Tests: `tests/test_server_workflow.py`

## Acceptance criteria
- [x] `POST /workflow/start` lance le worker continu en arriere-plan avec une reponse JSON stable
- [x] `POST /workflow/start` rejette un second demarrage si un worker existe deja
- [x] `POST /workflow/stop` reutilise le mecanisme d'arret gracieux existant
- [x] `POST /workflow/step` execute une seule etape supportee avec retour structure
- [x] Les erreurs API restent bornees et stables
- [x] `tests.test_server_workflow` passe
- [x] `python dev.py validate` passe sur l'etat courant du depot
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the implementation commit before status changes to `DONE`

## Prompt slices
- A: inspect worker/route existants et verrouiller le contrat start/stop/step
- B: implementer le controle workflow borne avec tests
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0012` on dedicated feature branch
- Confirmed `run_worker()` and stop-file logic already exist in `app.workers.continuous`
- Confirmed read-only workflow routes already exist in `src/app/server/routes/workflow.py`
- Added `WorkflowController` service for bounded background thread management
- Wired `WorkflowController` into `app.state` and server dependencies
- Implemented `POST /workflow/start`, `POST /workflow/stop`, and `POST /workflow/step`
- Extended `tests.test_server_workflow` to cover start, stop, step, rejection, and error cases

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK
- Implementation commit `3491937` pushed on `feature/evo-0012-workflow-control`
- GitHub Actions CI run `24155180928` -> success
- Final tracking-close validation and final HEAD GitHub Actions confirmation pending

## Follow-up notes
- WebSocket and live event streaming stay out of scope for this item and remain in `EVO-0013`
