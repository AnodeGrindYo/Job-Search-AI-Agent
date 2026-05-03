# 11b - Phase 10 asset slicing and import contract

## Status
INIT-0086-B — executed 2026-05-03  
Feeds: INIT-0086-C (runtime handoff), INIT-0093 (pixel-art production bible), INIT-0087 (visual/gameplay validation), EVO-0063

---

## Scope of this document

This document locks:
- per-family slicing rules (how source sheets are cut into usable pieces)
- atlas grouping strategy (which assets share texture atlases and at what size)
- animation metadata format (what must accompany every animated asset)
- Godot import expectations per family (filter mode, compression, resource type)

It does **not** define art foundation rules (grid size, palette, contrast, tile size) — those belong to INIT-0093.  
It does **not** define what metadata the runtime scene layer must receive from import — that belongs to INIT-0086-C.  
It does **not** define actual import pipeline code or GDScript — those belong to EVO-0063.  
It does not produce assets.

---

## Dependency notes

- Directory structure and naming conventions are locked by `11a_phase10_asset_families_and_naming_contract.md`.  
  This document consumes 11a; it does not redefine directories or filename patterns.
- Base resolution (640x360), aspect ratio (16:9), and grid (8 px) are locked by `11_phase10_asset_pipeline_and_import.md`.  
  Slicing expectations must be consistent with that coordinate space.
- Screen tier constraints from `10a_phase10_screen_inventory.md` apply here unchanged:  
  Tier 2 (`overlays/`, map-related props) remains deferred; `agent_base` remains locked.

---

## Per-family slicing rules

### `ui/` — interface structure

- **Resizable panels and HUD bars**: must use 9-slice layout.  
  The 9-slice corner dimensions must be multiples of the 8 px grid.  
  Godot import: create `StyleBoxTexture` with explicit `expand_margin_*` values matching the corner size.
- **Single-state UI elements** (badges, progress ring shells, static overlays): single-frame PNG, no sheet needed.
- **Multi-state UI elements** (buttons, tabs, toggle controls): deliver as a single horizontal sprite strip ordered:  
  `normal | hover | pressed | disabled`  
  4 frames minimum; each frame must be the same pixel size.
- **KPI widgets and card shells**: deliver as 9-sliceable single-frame PNG.  
  The content area (where runtime data is rendered) must be a visually clear empty zone.

### `icons/` — semantic pictograms

- Each icon is a single-frame PNG sized to a multiple of 8 px (typical: 16x16 or 24x24).
- State-variant icon sets (e.g., active/inactive, alert/normal) must be delivered as individual files using the naming convention from 11a, not packed into a row strip.  
  Grouping into atlases happens at the import stage, not the production stage.
- No transparency halos; alpha channel must be clean with no anti-aliased fringe (pixel art rule).

### `rooms/` — screen background scenes

- Each room is a single full-frame PNG at the base resolution (640x360) or at a clean 2× production size (1280x720) for high-density export.
- The room file must not embed characters, props, UI chrome, or text labels.  
  These are separate layers composed in the Godot scene tree.
- Variant files (e.g., `room_qg_overview_v001.png`, `room_qg_active_v001.png`) are allowed and expected.  
  Variants must differ in a documented, visible way (lighting state, animation state, decorative change).
- No sprite sheet or atlas grouping for rooms; each room is a standalone texture imported as `Texture2D`.

### `props/` — overlay decorations and objects

- Each prop is a single-frame PNG on transparent background.
- Props placed over a room must be sized relative to the 640x360 grid; they must not be oversized relative to the room they overlay.
- Animated props (e.g., terminal glow, particle overlay) must be delivered as a horizontal animation strip with the same frame dimensions.  
  See animation metadata rules below.
- Props are not grouped into atlases with room backgrounds; they may share an atlas with other props from the same screen if their combined sheet fits within the atlas size limit.

### `characters/` — character sprite sheets

- Each character is a single multi-state sprite sheet file (one `char_*_sheet_v001.png` per character).
- Sheet layout: **rows = animation states, columns = frames within state**.  
  State order must be documented in the animation metadata file for the character (see animation metadata section).
- All rows must use the same frame size (width × height). Frame dimensions must be multiples of 8 px.
- Pivot assumption: **bottom-center of the bounding box** is the canonical anchor point for all characters, unless an explicit exception is logged.
- Source `.aseprite` or equivalent files may accompany the sheet but are not required to be committed to the game/ directory.

### `cards/` — card face templates

- Each card template is a 9-sliceable single-frame PNG.  
  9-slice must preserve the card border/frame and leave the content zone empty.
- Card content zone must be explicitly sized (in pixels) and documented in the animation metadata note for that card type.
- No fully-flattened, content-filled card may be committed as a `card_*` asset.  
  Pre-filled demo cards (for screenshots or documentation) must live outside `game/assets/`.

### `overlays/` — world map and scan overlays

**DEFERRED.** No slicing rules apply until the map screen (Tier 2) is unblocked by INIT-0090 gate validation.  
The `overlays/` directory must remain empty.

### `fonts/` — bitmap and pixel-art fonts

- No slicing. Fonts are imported as-is by Godot.
- TTF/OTF fonts: import as `DynamicFont` with no mipmaps and no filtering.
- Pixel bitmap fonts (if used): deliver as PNG glyph sheet with a `.fnt` descriptor.  
  Godot import: `BitmapFont` resource.
- License note requirement (from 11a) applies unchanged.

### `animations/` — named animation resources

- No PNG assets in this directory; it holds only Godot `.tres` / `.res` resources.
- Each `.tres` file references frame data from a sheet in its source family directory (e.g., `characters/`, `ui/`).
- See animation metadata section for the mandatory content of each animation resource.

---

## Atlas grouping strategy

### Grouping rules

| Family | Atlas strategy |
|--------|---------------|
| `ui/` | Group by screen: all ui assets used exclusively by one screen go in a per-screen atlas. Shared ui assets (used across 2+ screens) go in a `shared_ui` atlas. |
| `icons/` | One global `icons` atlas for all icon files. Icons are small; a single 512x512 or 1024x1024 atlas covers all of Tier 1. |
| `rooms/` | No atlas. Each room is a standalone texture. |
| `props/` | Group by screen: props for the same screen go in a per-screen props atlas. |
| `characters/` | Each character sheet is a standalone texture. No cross-character atlas. |
| `cards/` | One global `cards` atlas for all card template files. |
| `overlays/` | Deferred. |
| `fonts/` | No atlas. |
| `animations/` | No atlas (resource files, not textures). |

### Atlas size limits

- Maximum atlas size: **2048×2048 px**.
- If a per-screen group would exceed 2048×2048, split into a second atlas (named `[screen]_a`, `[screen]_b`, etc.) and document the split.
- Minimum atlas size: do not create an atlas for fewer than 4 source files. A single standalone texture is preferred for very small groups.

### Atlas format

- All atlases: **PNG, lossless**, no mipmaps, no interpolation.
- Godot: import each atlas PNG as `Texture2D`; then create `AtlasTexture` resources pointing to sub-regions, or use `SpriteFrames` for animated sets.

---

## Animation metadata format

Every animated asset (character sheet, animated prop, animated UI element) must be accompanied by a companion metadata note.  
The note is a plain-text or Markdown file co-located in the same `game/assets/[family]/` directory, named:

```
[asset_basename]_meta.md
```

Example: `char_player_sheet_v001_meta.md` alongside `char_player_sheet_v001.png`.

### Mandatory fields per animation state

| Field | Description |
|-------|-------------|
| `state_name` | Canonical state identifier (snake_case, e.g., `idle`, `walk`, `alert`, `press`) |
| `row_index` | Zero-based row index on the sheet (for character sheets) |
| `frame_count` | Number of frames in this state |
| `frame_size_px` | Width × height of each frame in pixels |
| `loop` | `true` or `false` |
| `playback_fps` | Suggested frames-per-second at runtime (e.g., `8`) |
| `trigger` | What triggers this state (`always`, `on_hover`, `on_press`, `on_alert`, `on_enter`) |

### Reference frame counts (from `11_phase10_asset_pipeline_and_import.md`, locked here)

| State | Typical frame count |
|-------|-------------------|
| idle | 4 |
| walk / move | 4–6 |
| hover / press / select (UI) | 2–4 |
| progress ring / fill / sweep | 4 |
| one-shot action | 4–8 |
| alert / notification pulse | 2–4 |

These are reference values, not hard constraints. A documented deviation is allowed if the art direction requires it.

### Canonical character states (Tier 1)

For each of the six Tier 1 characters (player, scout, forge agent, strategist, auto-apply operator, interview coach):

| State | Required | Loop |
|-------|----------|------|
| idle | yes | yes |
| action | yes | one-shot |
| alert | yes | yes |
| depart | optional | one-shot |

Additional states beyond this set must be justified in the batch work log.

---

## Godot import expectations per family

These expectations must be satisfied when EVO-0063 implements the import pipeline.  
They are constraints, not instructions to write code now.

| Family | Import type | Filter | Compression | Mipmaps | Notes |
|--------|------------|--------|-------------|---------|-------|
| `ui/` | `Texture2D` | Nearest | Lossless | Off | 9-slice via `StyleBoxTexture` for resizable panels |
| `icons/` | `AtlasTexture` from global icons atlas | Nearest | Lossless | Off | Sub-regions defined per icon |
| `rooms/` | `Texture2D` | Nearest | Lossless | Off | Full-frame; no atlas |
| `props/` | `AtlasTexture` from per-screen atlas | Nearest | Lossless | Off | |
| `characters/` | `SpriteFrames` resource | Nearest | Lossless | Off | Frame regions from metadata |
| `cards/` | `AtlasTexture` from global cards atlas | Nearest | Lossless | Off | 9-slice metadata must be defined |
| `overlays/` | Deferred | — | — | — | |
| `fonts/` (TTF) | `DynamicFont` | — | — | — | No filter, no mipmap |
| `fonts/` (bitmap) | `BitmapFont` | Nearest | — | Off | Glyph sheet + .fnt descriptor |
| `animations/` | `.tres` resource | — | — | — | References existing `SpriteFrames` or `Texture2D` |

**Nearest filter is mandatory for all rasterized pixel-art assets.**  
Any import setting that applies bilinear or trilinear filtering to a pixel-art asset is a contract violation.

---

## Anti-drift rules

1. No atlas may mix assets from different families (e.g., no `ui/` frames packed into a `characters/` atlas).
2. No animated asset may be committed without a companion `_meta.md` file documenting all states.
3. No room asset may embed any prop, character, or UI chrome. Violations discovered during INIT-0087 visual validation must be treated as production defects and re-exported.
4. No `overlays/` asset may be added until the map screen (Tier 2) is explicitly unblocked.
5. No `agent_base` asset exists under any path. This rule is inherited from 11a and remains absolute.
6. Atlas size must not exceed 2048×2048 px. If a batch would cause overflow, it must be split before committing.
7. The `Nearest` filter rule for pixel-art assets may not be overridden by import presets or scene-level material settings.
8. Character sheet rows must correspond to animation states in the order declared in the companion metadata file. Reordering rows without updating the metadata is a contract violation.

---

## Locked facts

The following facts are locked by this document. Downstream items (INIT-0086-C, INIT-0093, INIT-0087, EVO-0063) must not redefine them.

1. Character sheets use row-per-state layout; pivot is bottom-center unless explicitly overridden with a logged reason.
2. Maximum atlas size is 2048×2048 px. No exceptions without a tracking item update.
3. All pixel-art textures import with Nearest filter and no mipmaps. This is unconditional.
4. Every animated asset requires a companion `_meta.md` file in the same directory.
5. Rooms are standalone textures; they are never grouped into atlases.
6. UI multi-state strips are ordered: normal → hover → pressed → disabled (4 frames minimum).
7. `overlays/` directory is deferred and must remain empty until Tier 2 is unblocked.
8. The `animations/` directory contains only Godot resource files; source sheets live in their family directory.
9. Card templates are 9-sliceable shells with a documented empty content zone; pre-filled cards are not `card_*` assets.
10. Global atlases exist for icons and cards; per-screen atlases exist for ui and props.

---

## Downstream handoff notes

- **INIT-0086-C** (runtime handoff): will consume the animation metadata format and character state contract defined here to specify what the runtime scene binding layer must receive when loading a character sheet.
- **INIT-0093** (pixel-art production bible): will add art foundation rules (grid size, palette, contrast, tile size, readability, animation budget) on top of the families/naming (11a) and slicing/import (11b) contracts locked here.
- **INIT-0087** (visual/gameplay validation harness): will reference the atlas grouping and room-layer-separation rules to define what a golden-image diff must assert.
- **EVO-0063** (asset import, runtime binding, scene composition): will implement the actual Godot import pipeline using the conventions locked here.
