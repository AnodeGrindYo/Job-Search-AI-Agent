# EVO-0065 - Desktop packaging, launcher, and distribution

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: See roadmap corrected execution order

## Scope
- implement the bounded desktop packaging and launcher path
- define diagnostics, failure handling, and honest distribution expectations
- ship a usable local desktop product path, not just dev-only commands

## Out of scope
- claiming a perfect cross-platform installer without validated evidence

## Acceptance criteria
- a bounded local package/launcher path exists
- backend + game startup failure modes are diagnosable
- distribution expectations are honest and documented

## Prompt slices
### A - packaging contract
Define package contents, launcher expectations, and failure modes.

### B - bounded packaging implementation
Implement the bounded local packaging/launcher path.

### C - diagnostics and operator flow
Implement or document startup diagnostics and operator recovery paths.

### E - tracking close
Record release-path limits and future hardening work.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Validation should stay bounded and honest; packaging is not done from a single happy-path boot.

## Follow-up notes
- Final phase 10 packaging item after runtime and validation foundations exist.
