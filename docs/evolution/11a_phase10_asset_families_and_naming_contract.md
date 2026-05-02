# 11a - Phase 10 asset families and naming contract

## Status
INIT-0086-A — executed 2026-05-02  
Feeds: INIT-0086-B (slicing and import rules), INIT-0086-C (runtime handoff), INIT-0093 (pixel-art production bible), EVO-0063

---

## Scope of this document

This document locks the canonical asset families, directory structure under `game/assets/`, and filename conventions for the Godot 4 desktop game client.

It does **not** define slicing rules, atlas grouping, or import presets — those belong to INIT-0086-B.  
It does **not** define what metadata runtime integration must receive — that belongs to INIT-0086-C.  
It does **not** define tile size, grid, palette, or animation budgets — those belong to INIT-0093 (pixel-art production bible).  
It does **not** define player-facing names, labels, or microcopy — those belong to INIT-0092.  
It does not produce assets or import code.

---

## Dependency notes

- Folder topology for `game/` is locked by `09a_phase10_topology_and_ownership_contract.md`.  
  The `game/assets/` sub-directories defined here must remain consistent with the topology declared in that document.
- Screen list and priority tiers are locked by `10a_phase10_screen_inventory.md`.  
  Asset family scope tracks the screen tier — no assets for deferred or locked screens before the gate conditions are met.
- `game/` does not yet exist on disk. This is a contract, not a description of current repo state.

---

## Tier scope constraint

All asset production must respect the tier boundary established by INIT-0090 and `10a_phase10_screen_inventory.md`.

| Tier | Screens | Asset production status |
|------|---------|------------------------|
| Tier 1 — vertical slice | qg, quests, forge, campaigns, journal | May be produced as explicit honest placeholders or final pixel-art |
| Shared / shell | shared, shell | May be produced as explicit honest placeholders or final pixel-art |
| Tier 2 — deferred | map, arena, laboratory, profile | Naming locked here; **production deferred** until INIT-0090 gate is met |
| agent_base | agent_base | **LOCKED** — no directory, no file, no placeholder (EVO-0062 de-prioritization) |

Any asset file referencing an `agent_base` screen is a protocol violation and must be rejected.

---

## Canonical asset families

Each family maps to a directory under `game/assets/`.  
Families are defined by their rendering role, not by the content of a single screen.

### `ui/` — interface structure
Panels, HUD bars, buttons, tabs, cards, form controls, badges, tooltips, KPI widget shells, and progress rings.  
These are reusable across screens. They must not bake a specific screen identity into their shape.  
Text labels must not be baked into `ui/` assets by default (see anti-drift rules below).

### `icons/` — semantic pictograms
Navigation destination marks, resource state indicators, campaign state indicators, action affordances, alert/notification symbols, and document/scan/world markers.  
Icons are atomic: one concept per file. Composite icon sets must remain separable into individual icon files.

### `rooms/` — screen background scenes
Full-background visual compositions representing a named place.  
One room background per screen; variants are allowed (e.g., day/night, active/idle) but must be named and counted explicitly.  
Rooms do not embed characters, props, or UI — those overlay in the scene tree.

| Screen | Room asset scope |
|--------|-----------------|
| qg | QG command room background (Tier 1) |
| quests | Quest board / missions environment background (Tier 1) |
| forge | Forge / workshop environment background (Tier 1) |
| campaigns | Campaign dispatch center background (Tier 1) |
| journal | Journal / live ops log background (Tier 1) |
| map | World scanner environment background (Tier 2 — deferred) |
| arena | Interview arena background (Tier 2 — deferred) |
| laboratory | Laboratory / doctrines environment background (Tier 2 — deferred) |
| profile | Profile build room background (Tier 2 — deferred) |

### `props/` — overlay decorations and objects
Foreground and midground decorative objects placed over a room background: terminals, desks, light effects, ambient particles, room-specific overlay layers.  
Props are separable from the room layer; they are never merged into the room background file.

### `characters/` — character sprite sheets
Player character and named agent sprites.  
Each character is one sheet file per character; multi-state sheets must document their frame layout (defined in INIT-0086-C).  
Character sheets must not embed UI chrome or room background.

Canonical character set for Tier 1:
- player character
- scout / intelligence agent
- forge agent / document specialist
- strategist / campaign coordinator
- auto-apply operator
- interview coach / advisor

Characters beyond this set are speculative. They must not be produced until a scene explicitly requires them and that scene is unblocked.

### `cards/` — card face templates
Visual shells for opportunity cards, campaign cards, company intel cards, and message/alert cards.  
Cards provide the background frame; text content is rendered at runtime.  
Fully-baked text cards (fixed content inside the card) are forbidden by default (see anti-drift rules).

### `overlays/` — world map and scan overlays
Node markers, arc connectors, heat-map gradients, scan-wave effects, territory markers.  
Scope: map screen (Tier 2). All `overlays/` assets are deferred until the Tier 2 gate is met.  
This directory exists in the naming contract for completeness; it must remain empty until the map screen is unblocked.

### `fonts/` — bitmap and pixel-art fonts
Only fonts that are freely usable or licensed for the project.  
Each font file must be accompanied by a brief license note in a `fonts/README.md` file (not inside the asset filename).  
System fonts may not be embedded as pixel-art bitmaps unless a production decision is explicitly logged.

### `animations/` — named animation resources
Standalone Godot `.tres` or `.res` animation resources not embedded in a scene.  
These reference frame data from character sheets or UI sprite sheets.  
This directory does not hold raw spritesheets; it holds named animation definitions that reference sheets in other family directories.

---

## Directory structure

The canonical `game/assets/` layout is:

```text
game/assets/
  ui/            ← panels, HUD bars, buttons, form controls, KPI widgets, badges
  icons/         ← navigation, resource, state, action, and notification pictograms
  rooms/         ← screen background compositions (one per screen per variant)
  props/         ← separable foreground/midground overlay objects
  characters/    ← character sprite sheets (one per character)
  cards/         ← card face templates (opportunity, campaign, company, message)
  overlays/      ← world-map and scan-wave overlays (Tier 2, deferred)
  fonts/         ← pixel/bitmap fonts with per-font license notes
  animations/    ← named Godot animation resources referencing other family sheets
```

This structure is authoritative.  
No additional top-level directory may be created under `game/assets/` without a tracking update that names the new family and justifies the addition.

---

## Filename conventions

### Pattern per family

| Family | Pattern |
|--------|---------|
| ui | `ui_[family]_[variant]_v[NNN].png` |
| icons | `icon_[family]_[name]_v[NNN].png` |
| rooms | `room_[screen]_[variant]_v[NNN].png` |
| props | `prop_[screen]_[name]_v[NNN].png` |
| characters | `char_[name]_sheet_v[NNN].png` |
| cards | `card_[family]_[variant]_v[NNN].png` |
| overlays | `overlay_[family]_[variant]_v[NNN].png` |
| fonts | `font_[name]_v[NNN].[ext]` |
| animations | `anim_[subject]_[state]_v[NNN].tres` |

### Field definitions

| Field | Rule |
|-------|------|
| `[family]` | lowercase, underscore-separated; matches the family sub-category label (e.g., `hud`, `nav`, `resource`) |
| `[variant]` | lowercase, underscore-separated; describes the visual or state variant (e.g., `normal`, `active`, `empty`, `hover`) |
| `[name]` | lowercase, underscore-separated; unique within the family |
| `[screen]` | one of the canonical screen identifiers from 10a: `qg`, `quests`, `forge`, `campaigns`, `journal`, `map`, `arena`, `laboratory`, `profile`, `shared`, `shell` |
| `[NNN]` | 3-digit zero-padded version number, starting at `001` |
| `[ext]` | file extension matching the actual format; `png` for rasterized assets, `tres` / `res` for Godot resources |

### Canonical examples

```text
ui_hud_resource_bar_v001.png
ui_panel_quest_card_base_v001.png
icon_nav_qg_v001.png
icon_resource_coverage_v001.png
room_qg_overview_v001.png
room_forge_idle_v001.png
prop_qg_terminal_active_v001.png
char_player_sheet_v001.png
char_forge_agent_sheet_v001.png
card_opportunity_normal_v001.png
card_campaign_active_v001.png
overlay_world_scan_wave_v001.png       ← deferred (Tier 2)
font_pixel_base_v001.ttf
anim_player_idle_v001.tres
anim_ui_ring_fill_v001.tres
```

### Versioning rule

- First committed version of a file is always `v001`.
- Revised versions increment the number: `v002`, `v003`, etc.
- Retired versions must not be deleted silently; a brief note in the batch work log should document the reason.
- Source files (e.g., `.aseprite`, `.xcf`) may use the same version number as the exported PNG they produced.

---

## Text-in-texture policy

Text labels must **not** be baked into texture assets by default.

Exceptions are allowed only for:
- decorative signage with no functional role (e.g., a background poster in the QG room)
- system-level non-runtime fonts embedded in the `fonts/` family

Any exception must be noted in the batch work log that produces the file.  
This rule is enforced here and extends the anti-drift rule stated in `docs/evolution/11_phase10_asset_pipeline_and_import.md`.

---

## Anti-drift rules

1. No asset file for `agent_base` may be created under any name or path until EVO-0062 is explicitly unblocked.
2. No Tier 2 asset may be produced before INIT-0090 gate validation has confirmed the Tier 1 vertical slice.  
   `overlays/` exists in the directory layout for naming integrity; it must remain empty until the map screen is unblocked.
3. No new top-level directory under `game/assets/` may be added without a tracking item update naming the family.
4. No asset batch may override the base naming pattern; variant suffixes must always appear after the base name and before the version suffix.
5. No asset batch may silently change the screen identifier field to a non-canonical value (see `[screen]` field definition above).
6. The `animations/` directory holds only Godot resource files. Raw spritesheets must live in their source family directory (e.g., `characters/`).
7. Version numbers must not jump (e.g., `v001` → `v003`) without a logged reason.

---

## Downstream handoff notes

- **INIT-0086-B** (slicing and import rules): will consume the directory structure and naming conventions defined here to describe how sheets are sliced, how atlases are grouped, and what import presets Godot should apply.
- **INIT-0086-C** (runtime handoff): will consume the character sheet and animation naming conventions to define what metadata the runtime binding layer must receive.
- **INIT-0093** (pixel-art production bible): will add art foundation rules (grid, palette, contrast, tile size, readability) on top of the families and naming locked here. INIT-0093 depends on this document.
- **EVO-0063** (asset import, runtime binding, scene composition): will implement the actual import pipeline using the conventions locked here and in INIT-0086-B/C.

---

## Locked facts

The following facts are locked by this document. Downstream items must not redefine them.

1. `game/assets/` has exactly 9 canonical sub-directories: `ui/`, `icons/`, `rooms/`, `props/`, `characters/`, `cards/`, `overlays/`, `fonts/`, `animations/`.
2. Filename version numbers are 3-digit zero-padded, starting at `001`.
3. The `[screen]` field in filenames must use canonical screen identifiers from `10a_phase10_screen_inventory.md`.
4. Text must not be baked into textures by default; exceptions require explicit logging.
5. The `overlays/` directory is deferred (Tier 2) and must remain empty until the map screen is unblocked.
6. No `agent_base` asset may be created until EVO-0062 is explicitly unblocked.
7. The `animations/` directory holds only Godot resource files; source sprite sheets stay in their family directory.
8. Tier 2 asset production is blocked until INIT-0090 gate is met.
