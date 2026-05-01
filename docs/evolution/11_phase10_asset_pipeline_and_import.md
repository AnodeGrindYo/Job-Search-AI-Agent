# 11 - Phase 10 asset pipeline and import contract

## Goal

Turn the asset plan into an importable, sliceable, runtime-usable contract for Godot.

## Global rendering contract

- Base logical resolution: **640x360**
- Aspect ratio target: **16:9**
- Window: **resizable**
- Scaling: integer scaling preferred when possible
- Letterboxing / pillarboxing: acceptable when needed to preserve readability and pixel integrity
- Grid: **8 px** modular rhythm

## Asset families

### UI
- HUD bars
- buttons
- tabs
- cards
- panels
- tooltips
- form controls
- filters
- badges
- KPI widgets

### Icons
- navigation
- resources
- campaigns
- interviews
- messages
- documents
- scan/world

### Rooms
- QG
- scanner
- forge
- dispatch center
- arena
- laboratory
- agent base
- boardroom/company dossier

### Characters
- player
- scout
- forge agent
- strategist
- auto-apply operator
- interview coach
- AI recruiter
- secondary NPCs

### Content cards
- quests/opportunities
- campaigns
- companies/intel
- messages/alerts

### World overlays
- nodes
- arcs
- heat maps
- scan waves
- markers

## Naming contract

### Directories
```text
game/assets/
  ui/
  icons/
  rooms/
  props/
  characters/
  cards/
  overlays/
  fonts/
  animations/
```

### Filenames
- `ui_[family]_[variant]_v001.png`
- `icon_[family]_[name]_v001.png`
- `room_[name]_[variant]_v001.png`
- `prop_[family]_[name]_v001.png`
- `char_[name]_sheet_v001.png`
- `card_[family]_[variant]_v001.png`
- `overlay_[family]_[variant]_v001.png`

Examples:
- `ui_shell_top_hud_v001.png`
- `char_player_sheet_v001.png`
- `room_qg_overview_v001.png`
- `card_opportunity_rare_v001.png`

## Slicing contract

### UI
- Prefer slice-friendly compositions
- Use 9-slice where panels are resizable
- Keep text mostly runtime-rendered, not baked into textures

### Characters
- Provide explicit animation strips or sheets
- Frame counts must be documented per state
- Pivot assumptions must be documented

### Rooms
- Keep room overview, props, and animation strips separable when possible
- Avoid one-piece paintings that cannot support scene composition

### Cards and widgets
- Preserve reusable shells
- Avoid fully flattened screens where components cannot be reused

## Animation contract

Minimum documentation per animated asset:
- state name
- frame count
- loop or one-shot
- suggested playback speed
- dependency on selection/hover/alert state

### Typical ranges
- idle: 4 frames
- walk: 4 to 6 frames
- hover/press/select UI cues: 2 to 4 frames
- rings / fills / sweeps: 4 frames is enough for deterministic capture and runtime reconstruction

## Godot import contract

Each batch should later yield enough information to create or update:
- texture import presets
- atlas grouping
- animation frame metadata
- pivot / anchor assumptions
- runtime ownership (which scene consumes the asset)

## Anti-drift rules

- No screen batch may invent a different palette family than the base contract.
- No asset batch may change the sprite scale midstream.
- No batch may bake paragraphs of text into textures unless the item explicitly requires decorative signage.
- No batch may treat screen composites as the only deliverable; reusable slices matter.
