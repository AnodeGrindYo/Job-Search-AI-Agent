# INIT-0086 - Asset pipeline, import, atlas, and animation contract

## Metadata
- Status: IN PROGRESS
- Phase: support
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/11a_phase10_asset_families_and_naming_contract.md, docs/evolution/10_phase10_screen_gameplay_spec.md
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
- INIT-0086-A (2026-05-02): `docs/evolution/11a_phase10_asset_families_and_naming_contract.md` produced; 9 canonical asset families locked; `game/assets/` directory structure locked (aligned with 09a topology); filename conventions locked with per-family patterns, field definitions, canonical examples, and versioning rules; text-in-texture policy stated; 8 locked facts; Tier 1 / Tier 2 / agent_base scope constraints stated; downstream handoff to INIT-0086-B, INIT-0086-C, INIT-0093, EVO-0063 explicit.

## Verification notes
- Tracking-only item; no runtime use claim yet.

## Follow-up notes
- Feeds EVO-0063 and all art-production coordination.
