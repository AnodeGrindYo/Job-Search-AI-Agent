# INIT-0074 - UI asset MIME fix for local desktop host

## Metadata
- Status: DONE
- Phase: support
- Branch: fix/init-0074-ui-asset-mime
- Related docs: src/app/server/ui.py, tests/test_server_ui.py, tracking/items/EVO-MASTER.md, memories/session/evo-progress.md
- Depends on: EVO-0014, INIT-0073

## Scope
- Fix the local desktop host so built UI JavaScript assets are served with a browser-executable MIME type on Windows.
- Keep the scope bounded to UI asset serving only; no product redesign, no route redesign, and no API contract expansion.
- Add targeted `unittest` coverage so the server contract fails if JavaScript assets regress to `text/plain`.
- Update tracking so the blank local desktop page is explained by the real root cause instead of being treated as a vague UI issue.

## Out of scope
- No desktop visual redesign in this support item.
- No new UI routes, no workflow changes, and no Ollama/model-center work.
- No mobile work and no `EVO-0041-D` implementation in this support item.

## Acceptance criteria
- [x] Built `.js` UI assets are served with `application/javascript` on the local FastAPI host.
- [x] Existing SPA index and route fallback behavior remain intact.
- [x] `tests/test_server_ui.py` asserts the JavaScript asset content type explicitly.
- [x] Relevant local validation passes on the current repository state.
- [x] Work is committed, pushed, and confirmed by CI on the branch HEAD.

## Prompt slices
- A: inspect the blank desktop UI symptom, confirm whether the frontend bundle is missing, blocked, or mis-served, and lock the bounded scope.
- B: fix the server-side UI asset MIME handling and add targeted coverage.
- C: validate, commit, push, and confirm CI on the branch HEAD.

## Work log
### Session 2026-04-28 23:10
- Started `INIT-0074` on `fix/init-0074-ui-asset-mime` after the local desktop UI rendered only the CSS background with no React shell.
- Confirmed the root page still served `index.html` and the CSS asset loaded, but the built JavaScript bundle was served as `text/plain` on Windows.
- Fixed the UI server helper so `FileResponse` receives an explicit MIME type derived from `mimetypes.guess_type`, with `.js` and `.mjs` forced to `application/javascript`.
- Added targeted server coverage to lock the JavaScript asset content type contract.
- Rechecked the live local host after restart and confirmed the React shell renders instead of a blank gradient.

## Verification notes
- `git diff --check`: OK on the current repository state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui tests.test_server_health -v`: OK, 7 tests on the current repository state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the current repository state.

## Follow-up notes
- This item fixes a delivery bug, not the desktop UX quality itself. The actual control-room redesign remains planned under `EVO-0046`.
