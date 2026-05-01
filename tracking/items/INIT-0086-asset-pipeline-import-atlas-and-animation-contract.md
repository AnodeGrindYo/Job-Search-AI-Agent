# INIT-0086 - Asset pipeline, import, atlas, and animation contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0086-asset-pipeline-import-and-animation-contract
- Related docs: docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/10_phase10_screen_gameplay_spec.md
- Depends on: INIT-0083, INIT-0084

## Scope
- define asset families, naming, slicing, atlas grouping, animation metadata, text-vs-texture rules, and Godot import expectations

## Out of scope
- full prompt-level asset generation for every batch, or actual import code

## Acceptance criteria
- asset families and naming are stable
- animation metadata expectations are explicit
- Godot import expectations are concrete enough for later runtime binding work

## Prompt slices
### A - families and naming
Define families, directories, and filename conventions.

### B - slicing and import rules
Define how sheets, atlases, and sliceable UI should be produced and imported.

### C - runtime handoff
Define what metadata later runtime integration must receive from generated batches.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item; no runtime use claim yet.

## Follow-up notes
- Feeds EVO-0063 and all art-production coordination.
