# EVO-0064 - Visual gameplay automation and human-visible regression tests

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement deterministic capture, golden images, replay-driven interactions, resize matrix, and human-visible assertions
- integrate these tests honestly into the repo validation story without pretending zero cost

## Out of scope
- full final CI cost optimization or unrelated backend tests

## Acceptance criteria
- key screen families have deterministic capture scenarios
- interaction replays exist for important visible state changes
- resize matrix is exercised for the main shell/screens

## Prompt slices
### A - harness foundation
Create the capture/replay/golden-image harness foundation.

### B - screen scenario implementation
Add representative scenarios for the major screens.

### C - resize and drift assertions
Implement resize-matrix checks and golden-image drift handling.

### D - validation integration
Integrate bounded game validation into repo-native validation entrypoints honestly.

### E - tracking close
Document cost, limits, and human-visible coverage.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- This item requires real automated validation; simple no-exception checks are insufficient.

## Follow-up notes
- This is a gating item for claiming the game track is trustworthy.
