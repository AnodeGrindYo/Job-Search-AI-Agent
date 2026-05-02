# INIT-0093 - Pixel-art production bible and animation budget contract

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0093-phase10-art-bible
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/11_phase10_asset_pipeline_and_import.md
- Depends on: INIT-0086

## Scope
- define the production rules for pixel-art scenes, props, characters, UI overlays, and animation budgets used in phase 10
- lock tile size, reference resolution, camera assumptions, palette/contrast rules, readability constraints, sprite scale, and placeholder policy
- bound the animation ambition so the art track remains feasible and interoperable

## Out of scope
- generating the final asset library itself
- broad concept-art exploration without production constraints
- high-frame-count animation ambitions that would destabilize scope

## Acceptance criteria
- the art bible specifies tile/grid conventions, nominal resolution(s), and scaling behavior
- text-baked assets are forbidden by default and exceptions are named explicitly
- animation budgets per class of asset are explicit enough to estimate cost and maintain consistency
- the contract explains how assets stay readable on desktop and on reduced-size companion/mobile surfaces

## Prompt slices
### A - lock art foundation
Define grid, resolution, scale, palette/contrast, and camera rules.

### B - lock asset classes and budgets
Define asset families, placeholder rules, and bounded animation budgets.

### C - lock readability and compatibility
Define how assets remain legible across scenes, HUD overlays, and size reductions.

## Work log
- Tracking item created to turn the desired visual direction into production rules.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until asset creation/import work begins.
- Future validation should include representative import/capture checks against the bible.

## Follow-up notes
- Feeds INIT-0086, EVO-0051, EVO-0063, and EVO-0064.
