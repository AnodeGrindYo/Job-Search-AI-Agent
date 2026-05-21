# Evolution Progress Memory

## Current state
- Current execution item: INIT-0106-A Campaign/batch HUD, menus, overlays, and notifications contract
- Allowed execution branch: dev
- Current phase: support / RPG Maker MZ agentic command-center correction and prototype preparation
- Historical branch to keep read-only: feature/init-0042-universal-onboarding

## What is done
- Phase 17 game API foundation is complete through EVO-0100.
- `/api/v1/game/session`, `/game/consent`, `/game/state`, `/game/commands/scan`, `/game/commands/qualify`, `/game/commands/build-drafts`, `/game/commands/pause`, `/game/commands/resume` are available as the game-facing facade.
- INIT-0101 remains the historical command reference documentation item.
- The RPG Maker MZ UIUX tracking bundle is integrated from INIT-0102 through INIT-0111 because INIT-0101 was already occupied.
- The support chain INIT-0102..INIT-0111 now defines the RPG Maker MZ agentic command-center lane.
- INIT-0102 was committed, then corrected by the agentic bundle: the skill map now forbids manual one-application-at-a-time gameplay and centers campaigns, batches, policies, agents, exceptions, pipeline metrics, and proof packs.
- INIT-0103 is now closed from the corrected industrial command-center blueprint. `docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md` locks campaign-scale processing, command-center rooms, batch/exception/policy review, API/workflow mapping, and handoffs to INIT-0104 and INIT-0109.
- INIT-0104 is closed from the corrected command-center blueprint. `docs/evolution/20_phase10_rpg_maker_mz_command_center_floor_plan.md` locks the compact map, nine rooms, stable event ids, passability/collision rules, first-pass route, and handoffs to INIT-0105, INIT-0106, and INIT-0109.
- INIT-0105 is closed from the corrected command-center blueprint and floor plan. `docs/evolution/21_phase10_rpg_maker_mz_agent_dialogue_contract.md` locks the Player Operator, visual agent roster, room placement, dialogue grammar, first-slice dialogue baselines, forbidden dialogue drift, and handoffs to INIT-0106 through INIT-0109.
- INIT-0106..INIT-0108 remain downstream constraints for the future command-center slice, not authority to skip directly to INIT-0109.

## What remains
- Execute INIT-0106-A to define campaign, batch, exception HUD, menus, overlays, and notifications from the corrected blueprint, floor plan, and agent dialogue contract.
- Do not execute INIT-0109-A until INIT-0106 through INIT-0108 constraints are handled or EVO-MASTER explicitly changes the authority.
- Keep the phase 10 implementation freeze and consent boundaries explicit until EVO-MASTER says otherwise.

## Blockers
- `INIT-0101` from the RPG Maker MZ bundle collides with the existing `INIT-0101-command-reference-documentation.md`, so no second INIT-0101 tracker file was added.
- The repository still contains legacy branch collisions (`INIT-0042`, `INIT-0072`, `INIT-0026`) that must be treated as historical exceptions only.

## Next prompt
- Execute `INIT-0106-A`: define campaign, batch, exception HUD and notification contract.

## Validation snapshot
- Last full repository validation recorded in tracking before this governance repair proposal: `python dev.py validate` -> 2197 tests OK + UI bundle build OK + smoke check OK.
