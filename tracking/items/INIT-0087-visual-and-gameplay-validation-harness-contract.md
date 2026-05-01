# INIT-0087 - Visual and gameplay validation harness contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0087-visual-gameplay-validation-harness-contract
- Related docs: docs/evolution/12_phase10_visual_gameplay_validation.md, docs/evolution/09_phase10_godot_game_architecture.md
- Depends on: INIT-0083, INIT-0084, INIT-0085

## Scope
- define deterministic capture, golden images, replay-driven validation, resize matrix, and human-visible assertions

## Out of scope
- final test implementation or full CI integration

## Acceptance criteria
- the validation layers are explicit
- human-visible assertions exist for the key screen families
- resize matrix expectations are defined

## Prompt slices
### A - validation layers
Define contract, smoke, visual, replay, resize, and human-visible layers.

### B - capture and replay harness
Define deterministic capture and interaction replay expectations.

### C - item-level validation mapping
Map the validation expectations back into future EVO acceptance criteria.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item; no new CI claims yet.

## Follow-up notes
- Feeds EVO-0064 and all phase 10 DONE criteria.
