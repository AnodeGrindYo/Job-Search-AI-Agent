# 09a - Phase 10 topology and ownership contract

## Status
INIT-0084-A — executed 2026-05-02  
Feeds: EVO-0050, INIT-0085, INIT-0086, INIT-0096

---

## Scope of this document

This document locks the `game/` folder topology, autoload responsibilities, and ownership of the shell / runtime / bridge concerns for the Godot 4 desktop game client.

It does **not** produce game screens, assets, or running code.  
It does not replace `docs/evolution/09_phase10_godot_game_architecture.md` — it extends it with explicit ownership rules.

---

## Authoritative folder topology

```text
game/
  project.godot
  autoload/
    app_runtime.gd          ← shell layer: bootstrap, lifecycle, feature flags
    screen_router.gd        ← shell layer: named-screen navigation, history, back-path
    api_client.gd           ← bridge layer: HTTP loopback, DTO translation, error surface
    event_hub.gd            ← runtime layer: internal event bus (no direct scene refs)
    game_state.gd           ← runtime layer: session-scoped derived player state
    visual_test_harness.gd  ← test layer: screenshot capture, replay, test-mode flag

  scenes/
    shell/                  ← main window bootstrap, safe-zone, top-level Nav
    qg/                     ← QG scene (vertical slice step 1)
    quests/                 ← Quêtes / opportunities (vertical slice step 2)
    forge/                  ← Forge / document build (vertical slice step 3)
    campaigns/              ← Campagnes / orchestration (vertical slice step 4)
    journal/                ← Journal / live ops (vertical slice step 5)
    map/                    ← Carte / world scanner (deferred past slice proof)
    arena/                  ← Arène / interview drills (deferred)
    laboratory/             ← Laboratoire / doctrines (deferred)
    profile/                ← Profil / candidate build (deferred)
    agent_base/             ← Agent base / room simulation — LOCKED until vertical slice proven
    shared/                 ← screen scaffold, HUD bar, resource widget, modal base

  ui/
    components/             ← reusable presenter nodes (cards, lists, state panels)
    themes/                 ← color palette, font, contrast tokens
    widgets/                ← KPI ring, resource bar, status badge, action button

  assets/
    ui/                     ← icons, decorations (no text baked by default)
    rooms/                  ← background scenes
    props/                  ← overlay props
    characters/             ← character sprites
    cards/                  ← card faces
    animations/             ← named animation resources

  tests/
    runtime/                ← unit tests for autoloads (headless)
    gameplay/               ← integration tests (scene + bridge stub)
    visual/                 ← golden-image captures
    replay/                 ← recorded interaction replays
```

Invariant: no directory outside `game/` is owned or mutated by the Godot client at runtime.

---

## Autoload responsibilities

Each autoload has a single responsibility and explicit invariants.

### `app_runtime.gd` — shell/bootstrap
- **Owns**: application lifecycle, startup sequence, feature flags, graceful shutdown
- **Does NOT own**: navigation, data fetching, player state, rendering
- **Invariant**: no scene is loaded before `app_runtime.gd` signals bootstrap complete
- **Invariant**: feature flags are read-only after bootstrap; runtime flag mutation is forbidden

### `screen_router.gd` — navigation
- **Owns**: mapping from named destinations to scene paths, navigation history, back-path safety, transition animations
- **Does NOT own**: data loading, player state, layout of individual screens
- **Invariant**: `screen_router` never triggers HTTP calls
- **Invariant**: every named screen destination is a string constant, never a raw path constructed at call site
- **Named destinations for vertical slice**: `QG`, `QUETES`, `FORGE`, `CAMPAGNES`, `JOURNAL`

### `api_client.gd` — bridge
- **Owns**: all HTTP communication with the Python FastAPI host, request queuing, DTO-to-view-model translation, error normalization
- **Does NOT own**: navigation, game state mutation, UI rendering, business rules
- **Invariant**: scene scripts never issue HTTP calls directly; all calls go through `api_client.gd`
- **Invariant**: `api_client.gd` returns typed view models or a typed error, never raw JSON dictionaries to scene scripts
- **Invariant**: no backend field identifier (e.g. `opening_id`, `application_id`, `source_key`) appears in the view model surface visible to scene scripts — use game-facing aliases (see INIT-0092 lexicon)

### `event_hub.gd` — event bus
- **Owns**: typed internal event signals, routing between autoloads and scene controllers
- **Does NOT own**: direct scene references, persistence, HTTP calls
- **Invariant**: no scene holds a direct reference to another scene via `event_hub.gd`
- **Invariant**: event payloads carry only view-model types, never raw backend responses

### `game_state.gd` — session state
- **Owns**: current screen context, active player identity reference, current resource values (see INIT-0091), live session counters
- **Does NOT own**: persistence to disk, HTTP calls, navigation, rendering
- **Invariant**: `game_state.gd` holds derived/composite values only; raw backend data is not stored here
- **Invariant**: resource values (couverture, pression, précision, rendement, élan, préparation, preuve, endurance) are surfaced here as typed properties after derivation — not sourced as raw API fields
- **Invariant**: `game_state` can be reset or stubbed in test mode without touching the bridge

### `visual_test_harness.gd` — test layer
- **Owns**: deterministic capture requests, replay injection, test-mode flag
- **Does NOT own**: any production game state or side effects when test-mode flag is off
- **Invariant**: `visual_test_harness.gd` has zero effect on production runtime behavior when test mode is disabled

---

## Layer ownership map

| Concern | Owner | May call |
|---------|-------|----------|
| Bootstrap and lifecycle | `app_runtime.gd` | `screen_router`, `event_hub` |
| Navigation | `screen_router.gd` | none (fires events only) |
| HTTP + DTO | `api_client.gd` | Python backend (loopback only) |
| Internal events | `event_hub.gd` | none |
| Session state | `game_state.gd` | `event_hub` (read), none (write except own signals) |
| Scene controllers | `scenes/<name>/` | `api_client`, `game_state`, `event_hub`, `screen_router` |
| Shared UI components | `scenes/shared/`, `ui/` | `game_state` (read-only), `event_hub` |
| Test capture | `visual_test_harness.gd` | `screen_router` (navigation in replay) |

---

## Ownership boundaries — what must NOT happen

- A scene controller must not hold a raw HTTP client or issue `HTTPRequest` nodes directly.
- `game_state.gd` must not have a reference to any scene node.
- `screen_router.gd` must not pre-fetch or cache data on behalf of the destination scene.
- `api_client.gd` must not modify game state directly; it emits signals or returns values.
- `event_hub.gd` must not be used to pass raw backend JSON payloads between subscribers.
- The `agent_base/` subtree must not be wired into the autoload graph or the vertical slice navigation until INIT-0090 vertical slice is proven.
- No scene may expose backend field names in user-visible labels, tooltips, or error messages (INIT-0092 constraint).

---

## Vertical slice topology scope

INIT-0090 defines the gate: **QG → Quêtes → Forge → Campagnes → Journal** is the minimum honest playable loop.

The topology above reserves exactly these five scene directories as first-priority scope. All other scene directories exist in the topology as placeholders but must not enter the navigation graph until the vertical slice is proven.

The `agent_base/` directory exists but is explicitly **locked out of navigation** until INIT-0090 is satisfied.

---

## Honest launcher expectations

This item (INIT-0084-A) locks topology and ownership only.  
The detailed launcher contract and failure/fallback rules are deferred to INIT-0084-B.

Interim rule: during incremental implementation, separate startup commands for the Python backend and the Godot editor/export are acceptable, provided they are honestly documented and not claimed as "one launcher" until INIT-0084-C locks that path.

---

## What this contract does not lock yet

- The local HTTP bridge endpoint contract and failure modes → **INIT-0084-B**
- The full screen inventory and navigation graph → **INIT-0085**
- Asset pipeline and import rules → **INIT-0086**
- Exact resource semantics and binding → **INIT-0091**
- Player-facing lexicon for scene names and labels → **INIT-0092**
- Screen-by-screen interaction and state matrix → **INIT-0094**
- Backend-to-fiction mapping → **INIT-0096**
