# EVO-0063 - Asset import, runtime binding, and scene composition

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- turn generated/validated asset batches into actual runtime resources
- define import presets, atlas grouping, animation binding, and replacement of placeholders
- connect assets to scene ownership

## Out of scope
- new art-direction planning that belongs in support items

## Acceptance criteria
- assets are not only stored; they are bound and used in scenes
- placeholder replacement is traceable
- runtime uses imported animations/widgets honestly

## Prompt slices
### A - import and grouping contract
Create the import preset and atlas grouping foundation.

### B - runtime binding
Bind imported assets into widgets, rooms, and characters.

### C - placeholder replacement flow
Implement bounded replacement of placeholders with validated assets.

### D - scene-composition reconciliation
Reconcile scene composition with actual imported assets.

### E - visual validation close
Capture representative scenes using the imported assets.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must prove runtime use, not only file presence.

## Follow-up notes
- Feeds final polish and packaging.
