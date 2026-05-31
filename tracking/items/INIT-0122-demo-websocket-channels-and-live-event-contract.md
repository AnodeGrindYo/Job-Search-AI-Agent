# INIT-0122 - Demo WebSocket channels and live event UX contract

## Metadata

- Status: PLANNED
- Phase: support / demo HTML UX and API parity backlog
- Branch: dev
- Depends on: INIT-0113, INIT-0093
- Commits: pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `demo/index.html`
  - `src/app/server/routes/`
  - `docs/evolution/20_demo_html_api_gap_backlog.md`
  - `docs/evolution/21_demo_uiux_operational_backlog.md`

## Context

The backend exposes WebSocket channels for workflow, discovery, intelligence, applications, interviews, learning and game. The demo currently subscribes to only part of that surface and may expect event names that do not match the backend contract.

From a UI/UX perspective, live events should increase confidence, not create noise. The operator needs connection state, meaningful event-to-panel updates, and a raw log for debugging unknown events.

## API surfaces to wire

- `WS /ws`
- Channels: `workflow`, `discovery`, `intelligence`, `applications`, `interviews`, `learning`, `game`

## UX intent

Make the demo feel alive while remaining debuggable. Important events should update relevant panels; unknown events should appear safely in a log instead of being ignored or crashing state.

## Screen model

- Live connection indicator distinct from HTTP health.
- Channel subscription controls or at least visible subscription list.
- Event stream log: time, channel, type, summary, raw details expandable.
- Contextual toasts for important events only.
- Panel reducers: event updates must refresh or patch the right surface without corrupting local state.

## Scope

- Align frontend event expectations with backend event types/channels.
- Subscribe to all relevant channels or document deliberate exclusions.
- Add reconnect/disconnected states.
- Add a live event log and unknown-event handling.
- Use events to refresh workflow/application/discovery/intelligence/game panels when safe.

## Out of scope

- No backend event schema rewrite.
- No UI state mutation from untrusted unknown event payloads.
- No noisy toast for every event.
- No hidden failure when WebSocket disconnects.

## Acceptance criteria

- [ ] Supported channels are documented and reflected in UI subscriptions.
- [ ] Unknown event types are displayed safely instead of ignored.
- [ ] Reconnect and disconnected states are visible.
- [ ] Events can update relevant panels without corrupting local state.
- [ ] The demo has a live event log that helps diagnose workflow/application/discovery actions.
- [ ] Manual test covers server restart while the demo page is open.
- [ ] HTTP health and WebSocket connection are represented as separate states.

## Verification notes

- UI/UX refinement pass created from the static `demo/index.html` versus API route audit.
- No product code modified in this tracking patch.
- This item must be implemented incrementally, behind the existing demo surface, without changing the active execution authority in `EVO-MASTER.md`.
- After applying this patch, run `python scripts/validate_tracking_governance.py`.
- When implementation starts, run targeted tests plus `python dev.py validate` before claiming ready.


## Prompt executable

```markdown
ITEM: INIT-0122-A - align demo live events with backend channels and add event log UX
BRANCH: dev
Update `demo/index.html` to align WebSocket channel subscriptions and event handling with backend channels. Add connection/reconnect states, a live event log, safe unknown-event rendering, and targeted panel refreshes for relevant events. Avoid noisy toasts and unsafe state mutation from unknown payloads.
```
