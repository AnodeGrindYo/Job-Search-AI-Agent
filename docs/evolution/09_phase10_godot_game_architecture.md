# 09 - Phase 10 Godot desktop-game architecture

## Statut d'implementation (re-priorisation 2026-05-02)

> **CADRAGE CONSERVE — IMPLEMENTATION GELEE**
>
> Ce document et les contrats phase 10 associes (09a, 09b, 09c) restent valides et a conserver.
> Toute implementation concrete Godot (scaffold game/, scenes, GDScript, assets, bridge Python-Godot, packaging) est **gelee** tant que la chaine moteur autonome n'est pas fermee.
>
> Prérequis ordonnes avant de rouvrir l'implementation :
> 1. Migration schema identite user_profile (first_name, last_name, email, phone, address en DB)
> 2. Corps lettre persiste en DB (INIT-0067)
> 3. EVO-0025 — generation candidature sur mesure
> 4. INIT-0066 — API pause/resume workflow
> 5. EVO-0026 — envoi automatise SMTP+webform
> 6. EVO-0027 — relance + detection reponse
>
> Condition de degel : EVO-0026 DONE + au moins un envoi reel trace en DB locale.
> Reference : `tracking/items/EVO-MASTER.md` section "Gel implementation phase 10"

## Goal

Lock the technical architecture for the real desktop-game product surface of FastJobCrawler.
This document does **not** delete the existing FastAPI + React control room. It clarifies the new target:

- **Godot 4** becomes the final desktop game client.
- **Python / FastAPI / SQLite** remain the source-of-truth engine.
- The game client is a **local desktop shell for strategy gameplay, command, and human-visible orchestration**.
- Mobile remains a future companion surface, not the source of truth.

## Locked stack decisions

### Desktop game client
- Engine: **Godot 4**
- Mode: 2D pixel-art + heavy UI + scene-based composition
- Default scripting target: **GDScript** unless a later bounded item proves a stronger need for C#
- Repo location target: `game/`

### Business engine
- Language/runtime: existing **Python** project
- API layer: existing **FastAPI** server extended only through tracked items
- Data source of truth: existing **SQLite** baseline until an explicit multi-user migration item changes it

### Local bridge
- Preferred first bridge: **local HTTP loopback** between Godot and the Python host service
- Optional later bridge: explicit IPC/native bridge only after the HTTP contract becomes a proven bottleneck
- The bridge must be explicit, testable, replayable, and decoupled from art/scene work

### Launch topology
- Final target: one repo-native local launcher path that starts:
  1. Python backend host
  2. Godot game client
- During incremental implementation, separate startup commands are acceptable if honestly tracked

## Product surface split

### Existing React UI
The React UI already present in `ui/` remains:
- a transitional control-room/operator surface,
- a debugging and admin-friendly shell,
- a fallback operator surface during migration.

### Godot game client
The Godot client becomes the canonical desktop-game product surface for:
- QG / command room
- world map / scanner
- quests / opportunities
- forge / document builds
- campaigns / orchestration
- journal / live ops
- interview arena
- laboratory / doctrines
- profile / candidate build
- agent base / room simulation

## High-level runtime topology

```text
+---------------------------+        HTTP loopback        +---------------------------+
| Godot 4 game client       | <----------------------->  | Python FastAPI host       |
| game/                     |                            | src/app/server/...        |
| scenes, assets, runtime   |                            | workflow, DB, planners    |
+---------------------------+                            +---------------------------+
          |                                                        |
          | imports / atlases / audio                              |
          v                                                        v
+---------------------------+                            +---------------------------+
| assets/ game runtime data |                            | SQLite + existing engine  |
+---------------------------+                            +---------------------------+
```

## Scene topology target

```text
game/
  project.godot
  autoload/
    app_runtime.gd
    api_client.gd
    event_hub.gd
    game_state.gd
    screen_router.gd
    visual_test_harness.gd
  scenes/
    shell/
    qg/
    map/
    quests/
    forge/
    campaigns/
    journal/
    arena/
    laboratory/
    profile/
    agent_base/
    shared/
  ui/
    components/
    themes/
    widgets/
  assets/
    ui/
    icons/
    rooms/
    props/
    characters/
    cards/
    animations/
  tests/
    runtime/
    gameplay/
    visual/
    replay/
```

## Runtime layers inside the game client

### Layer 1 - Shell and routing
- application bootstrap
- global theme
- screen router
- top-level navigation
- resize handling
- safe zones / letterboxing handling

### Layer 2 - Presentation components
- HUD
- panels
- cards
- bars / rings / KPI widgets
- shared screen scaffolds

### Layer 3 - Screen-specific controllers
- QG controller
- map controller
- quests controller
- forge controller
- campaigns controller
- journal controller
- arena controller
- laboratory controller
- profile controller
- agent-base controller

### Layer 4 - Bridge adapters
- backend API client
- DTO translation to game-facing view models
- polling / live update sync rules
- later WebSocket event adapter if needed

### Layer 5 - Validation harness
- deterministic screenshot scenes
- interaction replay runner
- resize matrix runner
- state-change visibility assertions

## Why Godot is appropriate here

The phase 10 product is no longer only a dashboard. It is a command/strategy game with:
- screens as places,
- rooms,
- characters,
- light animation,
- feedback loops,
- human-visible progression,
- stateful UI that must feel like a game.

That makes a true game engine a better final desktop shell than a web shell alone.

## Constraints locked by this architecture

- The Godot client must never become the source of truth for business data.
- The Python host must never be bypassed by hidden local state mutations inside the game.
- The scene system must stay testable headless where possible.
- The rendering system must be deterministic enough for golden-image tests.
- The game must remain desktop-first at phase 10.

## Anti-drift rules

- No item may claim a final game screen while relying on painterly static mockups with no scene/runtime contract.
- No item may claim gameplay completion from backend plumbing only.
- No item may claim mobile authority over the desktop host.
- No item may claim Godot integration while leaving API and validation contracts implicit.
