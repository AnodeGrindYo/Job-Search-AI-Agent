# EVO-0056 - Forge scene and document build views

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement the forge room and document-build views
- show variants, ATS visibility, queue/compile state, and recommendations
- present document preparation as a loadout/equipment workflow

## Out of scope
- PDF backend internals or free-form document editing beyond tracked scope

## Acceptance criteria
- active build and queued build states are visibly different
- ATS-related changes are visible to a human
- forge remains readable after resize

## Prompt slices
### A - forge contract
Define zones, variants, ATS feedback, and queue states.

### B - scene composition and data wiring
Implement the forge scene and bounded document-build data surfaces.

### C - interaction and queue behavior
Implement selection, queueing, and visible compile transitions.

### D - asset/runtime binding
Bind forge-room and document-related assets/placeholders honestly.

### E - visual and gameplay validation
Capture queue/build state differences and resize behavior.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must include visible state change captures for queued/active/compiled.

## Follow-up notes
- Feeds campaign launch readiness.
