# 10a - Phase 10 screen inventory

## Status
INIT-0085-A — executed 2026-05-02  
Feeds: INIT-0085-B (navigation/state map), EVO-0052 (session state + scene orchestration), EVO-0053 through EVO-0062

---

## Scope of this document

This document locks the canonical screen list, priority order, and scene folder mapping for the Godot 4 desktop game client.

It does **not** define navigation transitions, interaction contracts, state machines, or asset details.  
Those belong to INIT-0085-B, INIT-0094, and INIT-0086 respectively.

It does not produce running code or assets.

---

## Dependency notes

- Folder topology is locked by `09a_phase10_topology_and_ownership_contract.md`.
- HTTP endpoint surface is locked by `09b_phase10_http_bridge_contract.md`.
- Honest local launch path is locked by `09c_phase10_honest_local_launch_path.md`.
- `game/` does not yet exist on disk — the folder structure here is a contract, not a description of current repo state.

---

## Priority tiers

### Tier 1 — Vertical slice (must exist before any honest game claim)

These five screens constitute the minimum playable loop defined by INIT-0090.  
No screen outside Tier 1 may be partially implemented and presented as "a working game".

| Priority | Screen ID     | Display name     | Scene folder target   | Primary EVO | Notes |
|----------|---------------|------------------|-----------------------|-------------|-------|
| 1        | `qg`          | QG               | `game/scenes/qg/`     | EVO-0053    | Entry point; central command room |
| 2        | `quests`      | Quêtes           | `game/scenes/quests/` | EVO-0055    | Opportunity cards and mission surface |
| 3        | `forge`       | Forge            | `game/scenes/forge/`  | EVO-0056    | Document build and loadout preparation |
| 4        | `campaigns`   | Campagnes        | `game/scenes/campaigns/` | EVO-0057 | Wave launch and orchestration surface |
| 5        | `journal`     | Journal          | `game/scenes/journal/` | EVO-0058   | Live event feed and narrative strip |

### Tier 2 — Deferred until vertical slice is proven

These screens must not be scaffolded, stubbed, or partially wired before the Tier 1 loop has been validated end-to-end on real or explicitly-honested-placeholder backend data (see INIT-0090 gate).

| Priority | Screen ID      | Display name          | Scene folder target        | Primary EVO | Defer condition |
|----------|----------------|-----------------------|----------------------------|-------------|-----------------|
| 6        | `map`          | Carte / Scanner       | `game/scenes/map/`         | EVO-0054    | After Tier 1 slice proven |
| 7        | `arena`        | Arène                 | `game/scenes/arena/`       | EVO-0059    | After Tier 1 slice proven |
| 8        | `laboratory`   | Laboratoire           | `game/scenes/laboratory/`  | EVO-0060    | After Tier 1 slice proven |
| 9        | `profile`      | Profil                | `game/scenes/profile/`     | EVO-0061    | After Tier 1 slice proven |
| 10       | `agent_base`   | Base des agents       | `game/scenes/agent_base/`  | EVO-0062    | LOCKED — after vertical slice proven AND EVO-0062 explicitly un-blocked |

### Tier 3 — Secondary drill-down surfaces (not standalone screens)

These are not top-level navigation destinations. They are drill-down panels or overlays reachable from a Tier 1 or Tier 2 screen. They live in `game/scenes/shared/` or co-located in the parent screen folder.

| Surface ID         | Display name          | Owner screen | Notes |
|--------------------|-----------------------|--------------|-------|
| `company_dossier`  | Dossier entreprise    | `quests`     | Company intel panel, accessible from opportunity card |
| `messenger`        | Messagerie recruteurs | `journal`    | Conversation thread, reachable from Journal alerts |

---

## Shell screen (not a gameplay screen)

| Screen ID | Scene folder target    | Primary EVO | Notes |
|-----------|------------------------|-------------|-------|
| `shell`   | `game/scenes/shell/`   | EVO-0052    | Main window bootstrap, safe-zone, top-level nav bar, modal host |

The shell is the container, not a screen reachable by the player. It is never a navigation destination. It owns: main window sizing, safe-zone margins, top-level HUD strip, and modal/overlay stack.

---

## Canonical screen count

| Tier | Count | Screen IDs |
|------|-------|------------|
| Tier 1 (vertical slice) | 5 | qg, quests, forge, campaigns, journal |
| Tier 2 (deferred)       | 5 | map, arena, laboratory, profile, agent_base |
| Tier 3 (drill-down only) | 2 | company_dossier, messenger |
| Shell (container)       | 1 | shell |
| **Total**               | **13** | |

---

## Screen existence rules

1. A Tier 1 screen may be scaffolded as an honest placeholder scene before assets exist, provided the scene file clearly signals placeholder state (e.g., `VisualTestHarness.is_stub_mode()` returns true, or a visible on-screen label indicates "PLACEHOLDER").
2. A Tier 2 screen must not exist in the repo (even as an empty scene file) until the Tier 1 vertical slice has been proven through INIT-0090 gate validation.
3. `agent_base` in particular is LOCKED by EVO-0062 de-prioritization (see EVO-MASTER notes) and must not be scaffolded under any name until explicitly un-blocked.
4. Tier 3 surfaces must not be mistaken for standalone screens in navigation wiring — they have no top-level nav entry.

---

## INIT-0094 handoff boundary

This document locks **what** screens exist and their priority.  
INIT-0094 (screen-by-screen interaction contract and states matrix) will lock **how** each screen behaves: CTA placement, empty/loading/error/live state content, drill-down triggers, and back-navigation contracts.

No screen interaction behavior is defined here.

---

## INIT-0092 handoff boundary

Screen display names used in this document (QG, Quêtes, Forge, Campagnes, Journal, Carte, Arène, Laboratoire, Profil, Base des agents) are working names sourced from `10_phase10_screen_gameplay_spec.md`.  
INIT-0092 (product lexicon, microcopy, and forbidden jargon contract) may rename or formalize any of these display names. If it does, this document must be updated at that time with a reference note.

---

## Backend endpoint surface for Tier 1 screens

Cross-reference with `09b_phase10_http_bridge_contract.md` Section 3 for the full endpoint list.  
Quick lookup:

| Screen   | Primary backend route families |
|----------|-------------------------------|
| QG       | `/api/v1/dashboard`, `/api/v1/workflow` |
| Quêtes   | `/api/v1/openings`, `/api/v1/companies` |
| Forge    | `/api/v1/cv-profile`, `/api/v1/cv-documents` |
| Campagnes | `/api/v1/workflow`, `/api/v1/candidates` |
| Journal  | `/api/v1/workflow` + WebSocket `/ws` |

For full fallback behavior (stub mode, degraded mode), see `09c_phase10_honest_local_launch_path.md` Sections 6–7.

---

## Open questions deferred to later slices

- Final pixel resolution per screen (INIT-0093)
- Transition animation type between screens (INIT-0085-B)
- Portrait-mode support (not in scope for phase 10 desktop)
- Multi-window or sub-window routing (not in scope for this phase)
