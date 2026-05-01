# EVO-0054 - World map and scanner scene

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement map screen with regions, hubs, routes, and scanner overlays
- show coverage and density feedback
- support region selection and detail drill-down

## Out of scope
- campaign orchestration details or company dossier internals

## Acceptance criteria
- region selection is unmistakable
- scan activity is unmistakable
- map remains legible after resize

## Prompt slices
### A - map contract
Define overlays, region details, and visible state-change expectations.

### B - scene and data wiring
Implement the map/scanner scene and bounded data surfaces.

### C - interaction behavior
Implement region selection, drill-down, and scan feedback.

### D - asset/runtime binding
Bind overlays and related assets or placeholders honestly.

### E - visual and gameplay validation
Golden captures and interaction replays for selected/active states.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must include before/after selection captures and resize matrix checks.

## Follow-up notes
- Feeds campaign and opportunity discovery flows.
