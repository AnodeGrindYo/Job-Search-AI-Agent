# EVO-0060 - Laboratory, doctrines, and autonomy rules

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement doctrine graph, presets, thresholds, and autonomy rules as a real interactive scene
- make lock/unlock/select/active states readable

## Out of scope
- security policy or pairing mechanics for remote control

## Acceptance criteria
- doctrine states are human-visible
- changed autonomy settings are readable without raw data dumps
- the scene remains legible after resize

## Prompt slices
### A - laboratory contract
Define doctrine graph and visible state language.

### B - scene composition and wiring
Implement the laboratory scene and bounded doctrine data surfaces.

### C - interaction behavior
Implement selection, threshold changes, and visible active-path changes.

### D - asset/runtime binding
Bind graph/node assets or placeholders honestly.

### E - visual and gameplay validation
Capture locked/unlocked/selected/active differences and resize behavior.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation must prove visible doctrine-state distinctions.

## Follow-up notes
- Feeds higher-level automation control.
