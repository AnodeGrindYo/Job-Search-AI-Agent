# INIT-0090 - Honest vertical slice gate for the phase 10 game loop

## Metadata
- Status: PLANNED
- Phase: support
- Branch: feature/init-0090-phase10-vertical-slice-gate
- Related docs: tracking/items/EVO-MASTER.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/10_phase10_screen_gameplay_spec.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: INIT-0084, INIT-0085, INIT-0086, INIT-0087, INIT-0088, INIT-0089, INIT-0091, INIT-0092, INIT-0093, INIT-0094, INIT-0095, INIT-0096

## Scope
- define the single bounded player loop that proves the phase 10 game track is real, useful, and non-fraudulent
- lock the required screens, transitions, data states, honest placeholders, and proof conditions for that slice
- make the vertical slice the primary implementation gate before any broad scene explosion or room-simulation detour

## Out of scope
- shipping the full phase 10 game
- claiming final art completeness
- adding secondary fantasy systems that do not strengthen the core employment-conquest loop

## Acceptance criteria
- the slice is explicitly bounded to `QG -> Quetes -> Forge -> Campagnes -> Journal`
- each step identifies its minimum backend bindings, honest placeholders, and visible success/failure states
- the slice can be demonstrated in under 5 minutes by a human observer who understands the product promise without reading internal docs
- the tracker states clearly that `EVO-0062` is not a prerequisite for proving the game loop

## Prompt slices
### A - define the proof slice
Lock the exact loop, the permitted scope, the user journey, and the proof standard for the first honest playable slice.

### B - bind screens to reality
For each screen in the slice, define backend bindings, honest placeholders, transitions, and visible state changes.

### C - set implementation gate
Record what phase 10 work is blocked until the vertical slice exists, and what work may proceed in parallel without weakening the proof.

## Work log
- Tracking item created to prevent phase 10 from diluting into broad but shallow screen production.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only item until product work begins.
- Future validation must require deterministic proof captures or equivalent human-visible evidence for the complete slice.

## Follow-up notes
- Feeds EVO-0053 through EVO-0058 directly.
- Must remain the main gate before room simulation, decorative expansions, or wide content branching.
