# EVO-0058 - Journal, notifications, and live-ops scene

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement event timeline, read/unread states, severity, and highlight panels
- make live machine activity satisfying and legible

## Out of scope
- full mobile notifications or hidden-only event handling

## Acceptance criteria
- new events are visibly new
- critical vs routine is visible
- read vs unread is visible

## Prompt slices
### A - journal contract
Define event types, severity markers, and unread/read behavior.

### B - scene composition and wiring
Implement the journal scene and live event surfaces.

### C - interaction behavior
Implement read-state changes, filtering, and highlight navigation.

### D - asset/runtime binding
Bind cards, badges, and feed visuals honestly.

### E - visual and gameplay validation
Capture live-event arrival and read/unread visual differences.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must include deterministic event-arrival captures.

## Follow-up notes
- Feeds QG urgency and player perception of machine activity.
