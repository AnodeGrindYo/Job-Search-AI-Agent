# 10b — Phase 10 navigation graph and state map

## Status

| Field | Value |
|-------|-------|
| Item | INIT-0085-B |
| Status | FINAL |
| Produced | 2026-05-02 |
| Historical branch at time of writing | feature/init-0042-universal-onboarding (read-only history; do not reuse for new work) |
| Depends on | 09a_phase10_topology_and_ownership_contract.md |
| Depends on | 09b_phase10_http_bridge_contract.md |
| Depends on | 09c_phase10_honest_local_launch_path.md |
| Depends on | 10a_phase10_screen_inventory.md |
| Constraint guards | INIT-0090, INIT-0092, INIT-0094, INIT-0096 |

---

## Scope

This document locks the **navigation graph** and the **high-level shell state map** for the
phase 10 vertical slice.

It defines:

1. The shell as navigation container
2. The five Tier 1 navigable screens and their navigation properties
3. Authorized entry points (startup, backend states, error recovery)
4. Authorized transitions between screens
5. Forbidden and deferred transitions
6. The place of Tier 3 drill-down surfaces
7. The difference between global navigation, drill-down, and overlay/panel layers
8. The high-level shell state machine
9. Reentry and restoration rules
10. Anti-slop constraints

It does **not** define per-screen interaction detail, CTA placement, or state machine per
screen. Those belong to INIT-0094.

It does **not** produce GDScript code. Implementation is EVO-0052 scope.

---

## 1. The shell as navigation container

`screen_router.gd` (autoload, locked by 09a) is the **sole navigation authority** in the
game. Scene scripts never navigate directly. They emit navigation requests to `screen_router`
which:

- maintains a navigation history stack (forward/back support)
- transitions between top-level screens using Godot scene instancing
- exposes the current active screen to other autoloads via a signal
- enforces the Tier boundary: it refuses navigation to any screen outside the Tier 1 set
  until the INIT-0090 gate has been explicitly cleared

`game/scenes/shell/` hosts the outer window node: the HUD strip, safe-zone margins, and the
modal/overlay stack. It is never itself a navigation destination. It is always the parent
container.

### Navigation layers

Three layers are strictly distinct:

| Layer | Owner | What it includes |
|-------|-------|-----------------|
| **Global navigation** | `screen_router.gd` | Transitions between the 5 Tier 1 screens |
| **Drill-down** | The active screen scene | Sub-panels, detail views, overlays reachable from within a screen |
| **Overlay / modal** | Shell scene | Blocking error dialogs, system-level confirmations, degraded-mode banners |

Drill-down never changes the global navigation history. An overlay never triggers a global
screen transition. A global transition always clears active drill-down and overlay state.

---

## 2. The five Tier 1 navigable screens

| Screen ID   | Display name | Scene folder            | Default nav entry |
|-------------|--------------|-------------------------|-------------------|
| `qg`        | QG           | `game/scenes/qg/`       | Yes — first screen after probe |
| `quests`    | Quêtes       | `game/scenes/quests/`   | No |
| `forge`     | Forge        | `game/scenes/forge/`    | No |
| `campaigns` | Campagnes    | `game/scenes/campaigns/`| No |
| `journal`   | Journal      | `game/scenes/journal/`  | No |

All five screens are always reachable from the global nav strip when the shell is in
`screen_active` state (see Section 5). No screen in this list is conditionally locked
behind gameplay progress at this phase.

---

## 3. Authorized entry points

### 3.1 Application startup (cold start)

1. Shell scene loads; `app_runtime.gd` transitions shell state to `booting`.
2. `app_runtime.gd` calls the health probe via `api_client.gd`:
   `GET http://127.0.0.1:8420/api/v1/health`  
   (port is configurable; `8420` is the default; see 09c for the corrected value)
3. If probe succeeds within timeout: state becomes `connected_ready`.
4. If probe fails (connection refused, timeout, unexpected response): state becomes
   `degraded_ready`.
5. In both cases the shell transitions to `screen_active` targeting `qg` as the first screen.

### 3.2 Backend connected (probe success)

- Shell operates in `connected_ready` mode.
- All five Tier 1 screens load live data from the backend via `api_client.gd`.
- The global nav strip is fully active.

### 3.3 Backend absent or degraded (probe failure)

- Shell operates in `degraded_ready` mode.
- All five Tier 1 screens load stub view models via `visual_test_harness.gd` stub mode
  or display explicit empty/placeholder states.
- A non-blocking degraded-mode banner is visible in the shell HUD strip.
- The player can still navigate between all five screens.
- Screens must not crash, must not be blank. Empty/stub states are mandatory (INIT-0094
  will specify exact content per screen).
- No backend field name or HTTP status code is exposed to the player (INIT-0092 and
  INIT-0096 guard this).

### 3.4 Return from recoverable error

A `recoverable_error` state may occur during a live session (e.g., a request times out
mid-session). On recovery:
- Shell transitions back to `screen_active` on the same screen that was active before the
  error.
- Navigation history is preserved.
- The recoverable error overlay is dismissed.
- The screen reloads its data silently.

---

## 4. Authorized transitions between screens

All five Tier 1 screens are reachable from all other Tier 1 screens via the global nav strip.
The navigation graph is therefore **fully connected** for Tier 1.

```
qg <-> quests <-> forge <-> campaigns <-> journal
 \_______↑_______________↑______________↑_______/
         (all directly reachable from any screen)
```

In addition, the following **contextual forward transitions** are authorized (these are not
exclusive; they supplement free navigation):

| From screen | Contextual trigger | Target screen | Trigger condition |
|-------------|-------------------|---------------|-------------------|
| `qg`        | Elite opportunity alert tapped | `quests` | Alert contains an opportunity reference |
| `qg`        | Campaign alert tapped | `campaigns` | Alert contains a campaign reference |
| `qg`        | Journal strip tapped | `journal` | Player taps the live journal strip |
| `quests`    | "Go to Forge" CTA on opportunity card | `forge` | Opportunity has a buildable document |
| `quests`    | "Launch campaign" CTA | `campaigns` | Opportunity card has a launchable scope |
| `forge`     | "Go to campaigns" CTA after queued build | `campaigns` | Build queued or compiled |
| `campaigns` | "Open journal" CTA | `journal` | Post-launch feedback visible in journal |

These contextual transitions are the **recommended UX paths** but are not mandatory routing
constraints. The player may always use the nav strip instead.

Back navigation:

- `screen_router.gd` maintains a history stack (depth: 10 screens maximum).
- A back button or gesture reverts to the previous screen in the stack.
- History is cleared on application relaunch and on returning from a fatal error state.

---

## 5. Forbidden and deferred transitions

### Forbidden at this phase (hard constraints)

| Constraint | Reason |
|------------|--------|
| Navigation to any Tier 2 screen (`map`, `arena`, `laboratory`, `profile`) | Tier 2 screens must not exist until INIT-0090 gate cleared |
| Navigation to `agent_base` | Explicitly LOCKED by EVO-0062 de-prioritization |
| Navigation to a drill-down surface via the global nav strip | Drill-downs are not top-level destinations |
| Navigation triggered from `api_client.gd` | Bridge must not navigate; callers navigate (09a invariant) |
| Exposing a backend route name, HTTP status code, or DB field in a transition event | INIT-0096 and INIT-0092 guard this |

### Deferred (allowed in future phases)

| Deferred capability | Deferred to |
|--------------------|-------------|
| Deep-link navigation to a specific opportunity card | EVO-0055 or later |
| Push-notification-triggered navigation | EVO-0058 or later |
| Tier 2 screen navigation | After INIT-0090 gate validated |
| Multi-window or sub-window routing | Not in scope for phase 10 |

---

## 6. Tier 3 drill-down surfaces

Two Tier 3 surfaces exist (locked by 10a):

| Surface ID        | Display name          | Reachable from |
|-------------------|-----------------------|----------------|
| `company_dossier` | Dossier entreprise    | `quests` screen |
| `messenger`       | Messagerie recruteurs | `journal` screen |

### Drill-down rules

1. A Tier 3 surface is always opened from within its parent screen. It is never reachable
   from the global nav strip or from any other screen.
2. A Tier 3 surface does not push to the global navigation history stack. It is local
   to the parent screen's internal state.
3. Closing a Tier 3 surface returns to the parent screen at its previous internal state,
   not to a different top-level screen.
4. A Tier 3 surface may be implemented as:
   - an overlay panel sliding in from the side
   - a modal dialog
   - a detail sub-node within the parent scene
   The implementation choice belongs to the parent EVO item (EVO-0055 for `company_dossier`,
   EVO-0058 for `messenger`).

---

## 7. Shell state machine

The shell has six high-level states. Only `screen_router.gd` and `app_runtime.gd` may
trigger state transitions.

### States

| State | Description |
|-------|-------------|
| `booting` | Shell is loading its own scene tree; autoloads are being set up |
| `probing_backend` | `api_client.gd` is executing the health probe; no screen loaded yet |
| `connected_ready` | Probe succeeded; backend is reachable; live mode active |
| `degraded_ready` | Probe failed or timed out; stub/empty mode active; banner visible |
| `screen_active` | A Tier 1 screen is mounted and the player can navigate |
| `recoverable_error` | A mid-session request failed in a recoverable way; overlay visible |

Note: `connected_ready` and `degraded_ready` are backend-connection substates that co-exist
with `screen_active`. Once the shell enters `screen_active`, the backend-connection substate
is tracked separately and can change without triggering a full state transition.

### Transitions

```
booting
  → probing_backend          (app_runtime triggers probe on _ready)

probing_backend
  → connected_ready          (health probe returns {"status": "ok"} within timeout)
  → degraded_ready           (probe times out, connection refused, or unexpected response)

connected_ready
  → screen_active[qg]        (immediately; qg is the first screen)
  → degraded_ready           (backend drops mid-session; detected by api_client)

degraded_ready
  → screen_active[qg]        (immediately; stub mode is active)
  → connected_ready          (background retry probe succeeds)

screen_active
  → screen_active[other]     (player navigates; history updated)
  → recoverable_error        (mid-session request fails in recoverable class)
  → degraded_ready           (backend becomes unreachable mid-session)

recoverable_error
  → screen_active[same]      (player dismisses overlay or retry succeeds)
  → degraded_ready           (backend confirmed lost during recovery attempt)
```

### State invariants

1. The shell never shows a blank window. At every state, something meaningful is visible.
2. In `probing_backend`, a loading indicator or boot splash is shown.
3. In `degraded_ready` and `screen_active` when degraded: a persistent banner informs the
   player that the backend is not connected. The banner uses player-facing language
   (INIT-0092 will finalize wording); it must not say "HTTP error" or "502" or "timeout".
4. In `recoverable_error`, an overlay is shown with a dismiss/retry action. The underlying
   screen remains mounted but does not refresh until recovery succeeds.
5. There is no `fatal_error` state that blocks the shell indefinitely. Any fatal condition
   falls back to `degraded_ready` (stub mode) after a bounded retry budget.

---

## 8. Reentry and restoration rules

| Situation | Behavior |
|-----------|----------|
| Application relaunch after normal close | Always starts at `qg`; no session restoration |
| Application relaunch after crash | Same as normal relaunch; always `qg` |
| Return from `recoverable_error` | Returns to the same screen and same drill-down position |
| Backend reconnects while in `degraded_ready` | Shell transitions to `connected_ready`; active screen reloads data; banner dismissed |
| Backend drops while in `screen_active` | Shell moves to `degraded_ready`; active screen switches to stub/empty display; banner shown |

Session state (active screen, drill-down position) is held in `game_state.gd`. It is
in-memory only at this phase. No persistence contract is defined here. Persistence rules are
deferred to EVO-0052 or a later explicit item.

---

## 9. Anti-slop constraints

These are hard constraints that any implementation of this navigation contract must respect:

1. **No navigation to Tier 2 screens** until INIT-0090 gate is explicitly proven. The
   `screen_router.gd` implementation must guard this actively, not passively.
2. **No dependency on a "perfect" backend**. The shell must reach `screen_active` in all
   four startup scenarios (connected, absent, slow, wrong config — see 09c Section 4).
3. **No backend jargon exposed to the player** in navigation events, screen names, or
   transition labels. Screen IDs (`qg`, `quests`, `forge`, `campaigns`, `journal`) are
   internal identifiers. Display names are in the INIT-0092 product lexicon.
4. **No ghost navigation wiring**. A screen that does not yet exist on disk must not be
   referenced by name in `screen_router.gd`. If a future screen is not yet scaffolded,
   it must not appear as a navigation target, even as a commented-out path.
5. **No implicit global state mutations during navigation**. Transitioning between screens
   must not silently alter `game_state.gd` fields. State changes must be explicit and
   come from callers, not from the router.
6. **No navigation-induced HTTP calls**. Navigating to a screen does not automatically
   trigger data fetching inside `api_client.gd`. Scenes request their own data on `_ready`.

---

## 10. Handoff to INIT-0085-C

INIT-0085-C (screen ownership close) will:

- Record which EVO item owns each Tier 1 runtime surface (already partially in 10a)
- Close the INIT-0085 planning item formally

INIT-0094 (screen-by-screen interaction contract and states matrix) will add:

- Per-screen CTA placement
- Per-screen empty/loading/error/live state content
- Per-screen drill-down trigger conditions and back-navigation detail

This document stops at the navigation boundary. The internal behavior of each screen is
INIT-0094 territory.
