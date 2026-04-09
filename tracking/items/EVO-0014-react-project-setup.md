# EVO-0014 - React project setup

## Metadata
- Status: DONE
- Phase: 3
- Branch: feature/evo-0014-react-setup
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md
- Depends on: EVO-0001, EVO-0007, EVO-0013

## Scope
- Scaffold React UI under `ui/`
- Router client-side et layout global sans pages metier completes
- Client REST et client WebSocket reutilisables
- Build statique Vite servi par FastAPI
- Validation repo-native du build UI via `dev.py`
- Files: `ui/`, `src/app/server/`, `dev.py`, `docs/development.md`
- Tests: `tests/test_server_ui.py`

## Acceptance criteria
- [x] Le depot contient un scaffold React/Vite minimal sous `ui/`
- [x] Le frontend expose un router avec layout, navigation et pages placeholders
- [x] Un client REST et un client WebSocket reutilisables existent cote UI
- [x] Le build frontend genere un bundle statique servi par FastAPI
- [x] Les routes SPA cote client retombent sur `index.html` sans casser l'API
- [x] `python dev.py install` bootstrap la toolchain UI de maniere repo-native
- [x] `tests.test_server_ui` passe
- [x] `python dev.py validate` passe sur l'etat courant du depot
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: inspect docs UI, verrouiller le bootstrap technique et le mode de build
- B: implementer le scaffold React/Vite, le layout, les clients API/WS et le service statique FastAPI
- C: rerun validation, update tracking, commit, push, and confirm GitHub Actions for the final HEAD

## Work log
- Started `EVO-0014` on dedicated feature branch
- Confirmed there was no existing Node or frontend scaffold in the repository
- Locked the local strategy on a repo-local Node runtime under `.tmp/nodeenv` driven by `dev.py`
- Added a Vite + React + React Router scaffold under `ui/` with a responsive control-room shell and placeholder routes
- Added reusable frontend REST and WebSocket clients and wired the shell to backend health and live connection status
- Added FastAPI UI serving with SPA fallback that preserves `/api/v1/*` and `/ws`
- Extended `dev.py install` and `dev.py validate` so the frontend toolchain and bundle are part of the repo-native workflow
- Added Python server tests for static bundle serving and updated `test_dev_workflow` for the new UI-aware workflow
- Implementation commit `7f22c38` pushed on `feature/evo-0014-react-setup`
- GitHub Actions CI run `24173157845` confirmed green on implementation commit `7f22c38`

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v` -> OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v` -> OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_websocket -v` -> OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_dev_workflow -v` -> OK
- `.\.venv\Scripts\python.exe dev.py install` -> OK
- `.\.venv\Scripts\python.exe -c "import dev, sys; raise SystemExit(dev.run_ui_build())"` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK
- GitHub Actions CI run `24173157845` -> success

## Follow-up notes
- Les pages metier detaillees restent hors scope pour `EVO-0014`
