# INIT-0084 - Godot project topology and Python backend bridge contract

## Metadata
- Status: IN PROGRESS (A done; B and C remain)
- Phase: support
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/12_phase10_visual_gameplay_validation.md, docs/development.md
- Depends on: INIT-0083

## Scope
- define the future `game/` project topology, autoload split, bridge adapters, local launcher path, and fallback rules

## Out of scope
- product game screens, asset production, or mobile companion execution

## Acceptance criteria
- the `game/` topology is defined concretely enough to scaffold
- the local backend bridge rules and honest launcher expectations are explicit
- the item maps runtime ownership clearly enough for downstream scene items

## Prompt slices
### A - topology and ownership — DONE 2026-05-02
Lock the folder topology, autoload responsibilities, and ownership of shell/runtime/bridge concerns.
Output: `docs/evolution/09a_phase10_topology_and_ownership_contract.md`
- `game/` folder topology with annotated ownership
- all six autoloads defined with single responsibility, invariants, and explicit forbidden behaviors
- layer ownership map table
- ownership boundary anti-patterns
- vertical slice topology scope (QG → Quêtes → Forge → Campagnes → Journal are the only navigable scenes until INIT-0090 is satisfied; `agent_base/` explicitly locked out)
- interim honest launcher expectations (detailed bridge/launcher contract deferred to B and C)

### B - bridge contract
Define the local HTTP bridge and visible failure/fallback behavior.

### C - launcher and follow-up gates
Define the honest local launch path and what is still deferred.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- 2026-05-02: INIT-0084-A executed. Topology, autoload ownership, layer map, and boundary rules locked in `docs/evolution/09a_phase10_topology_and_ownership_contract.md`. Respects constraints from INIT-0090 (vertical slice gate), INIT-0091 (resource derivation rule), INIT-0092 (no backend jargon in view models), INIT-0094 (state handling in scene controllers), INIT-0096 (bridge as sole translation point). INIT-0084-B and INIT-0084-C remain to execute.

## Verification notes
- Topology contract present at `docs/evolution/09a_phase10_topology_and_ownership_contract.md`: OK
- Autoload invariants documented for all 6 autoloads: OK
- Vertical slice scope boundary explicit: OK
- agent_base lock-out rule recorded: OK
- No product tests required for this documentation-only slice.

## Follow-up notes
- Feeds EVO-0050 directly.
- INIT-0084-B and INIT-0084-C remain open.
