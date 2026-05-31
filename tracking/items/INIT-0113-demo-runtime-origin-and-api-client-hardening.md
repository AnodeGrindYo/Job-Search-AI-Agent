# INIT-0113 - Demo runtime, connection UX and API client hardening

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0112
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

`demo/index.html` hardcodes `http://127.0.0.1:8420/api/v1` and `ws://127.0.0.1:8420/ws`. This breaks phone demos, HTTPS tunnels, Cloudflare, and reverse-proxy setups because `127.0.0.1` points to the client device. The current API helper also swallows errors into `null`, which makes backend failures look like empty data instead of explicit operational failures.

From a UI/UX perspective, this is the first credibility layer: before any product feature can feel real, the user must immediately understand whether the demo is connected, degraded, offline, or unable to provide backend-backed data.

## API surfaces to wire

- `GET /health`
- `WS /ws`

## UX intent

Make connection state obvious, recoverable, and demo-safe. The operator must be able to open the page on Windows, Arch Linux, a phone, or a Cloudflare tunnel and see exactly what is connected, which URL is used, and why an action failed.

## Screen model

- Global connection chip: `online`, `degraded`, `offline`, `using override`.
- Collapsible API debug drawer: base URL, WS URL, last request, status code, latency, response excerpt, last error.
- Per-action inline error: short human message, retry button, technical detail available on demand.
- No browser-generated substitute data in demo mode. If backend data is unavailable, show an empty, degraded or error state with the reason.

## Scope

- Replace hardcoded API and WebSocket URLs with same-origin runtime resolution.
- Support HTTPS/WSS automatically when served through a public tunnel.
- Keep a deliberate override mechanism for local developer edge cases.
- Centralize all API calls through one client preserving route, status, backend body, duration, and last failure.
- Add a visible demo-safe debug/status panel.
- Add retry affordances for health, dashboard, workflow and primary table loads.

## Out of scope

- No backend route changes.
- No new authentication system.
- No local substitute dataset that hides a real API error during demo mode.
- No cosmetic-only status indicator that is not backed by real health/WS state.

## Acceptance criteria

- [ ] `API_BASE` defaults to `${window.location.origin}/api/v1`.
- [ ] `WS_URL` defaults to `wss://host/ws` on HTTPS and `ws://host/ws` otherwise.
- [ ] A controlled override path exists and is visible in debug output.
- [ ] The page exposes a persistent connection state chip with `online`, `degraded`, `offline`, and `override` states.
- [ ] Every non-2xx response exposes status and backend message in the UI.
- [ ] Timeout, network failure, CORS/mixed-content failure, and JSON parse failure are differentiated.
- [ ] The user can retry failed primary loads without refreshing the page.
- [ ] Manual test covers Windows localhost, Arch Linux localhost, Cloudflare HTTPS tunnel, and phone browser.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0113-A - harden demo runtime API, WebSocket and connection UX
BRANCH: dev
Modify only `demo/index.html` first. Replace hardcoded localhost API/WS URLs with same-origin runtime resolution, add an explicit optional override, centralize API error handling, and expose a visible connection/debug panel. The UI must clearly distinguish online, degraded, offline, override and backend-data-unavailable states. It must not invent data when the API is unavailable. Keep behavior compatible with the existing local demo.
```
