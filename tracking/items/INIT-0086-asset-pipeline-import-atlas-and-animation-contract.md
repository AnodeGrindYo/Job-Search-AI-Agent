# INIT-0086 - Asset pipeline, import, atlas, and animation contract

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/11_phase10_asset_pipeline_and_import.md, docs/evolution/11a_phase10_asset_families_and_naming_contract.md, docs/evolution/11b_phase10_asset_slicing_and_import_contract.md, docs/evolution/11c_phase10_asset_runtime_handoff_contract.md, docs/evolution/10_phase10_screen_gameplay_spec.md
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
- INIT-0086-B (2026-05-03): `docs/evolution/11b_phase10_asset_slicing_and_import_contract.md` produced; per-family slicing rules locked for all 9 families (ui/icons/rooms/props/characters/cards/overlays/fonts/animations); atlas grouping strategy locked (global for icons+cards, per-screen for ui+props, standalone for rooms+characters, deferred for overlays); animation metadata format locked (companion _meta.md, mandatory fields: state_name/row_index/frame_count/frame_size_px/loop/playback_fps/trigger); canonical Tier 1 character states locked (idle/action/alert/depart); Godot import expectations table locked per family (Nearest filter, lossless, no mipmaps for all pixel-art); 10 locked facts; 8 anti-drift rules; downstream handoff to INIT-0086-C, INIT-0093, INIT-0087, EVO-0063 explicit.
- INIT-0086-C (2026-05-04): `docs/evolution/11c_phase10_asset_runtime_handoff_contract.md` produced; core principle of name-based binding locked (no versioned path literals in scene scripts); AssetRegistry contract locked (held by app_runtime.gd, loaded from asset_manifest.json); manifest schema locked (JSON, keyed by family then canonical name using `::` separator, atlas sub-regions via `#id` fragment); typed AssetRegistry API surface locked (room/icon/character_frames/card/ui_texture/font/animation/card_content_zone); per-family runtime binding requirements locked for all 9 families; placeholder/stub rules locked; manifest validation pre-conditions locked (6 checks EVO-0063 must perform); 10 locked facts; 6 anti-drift rules; downstream handoff to EVO-0063, EVO-0050, INIT-0087, INIT-0093 explicit.

## Verification notes
- Tracking-only item; no runtime use claim yet.

## Follow-up notes
- Feeds EVO-0063 and all art-production coordination.
