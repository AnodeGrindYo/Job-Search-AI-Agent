# Evolution Progress Memory

## Current state
- Current execution item: INIT-0103-A RPG Maker MZ product interface blueprint
- Allowed execution branch: dev
- Current phase: support / RPG Maker MZ UIUX prototype preparation
- Historical branch to keep read-only: feature/init-0042-universal-onboarding

## What is done
- Phase 17 game API foundation is complete through EVO-0100.
- `/api/v1/game/session`, `/game/consent`, `/game/state`, `/game/commands/scan`, `/game/commands/qualify`, `/game/commands/build-drafts`, `/game/commands/pause`, `/game/commands/resume` are available as the game-facing facade.
- INIT-0101 remains the historical command reference documentation item.
- The RPG Maker MZ UIUX tracking bundle is integrated from INIT-0102 through INIT-0111 because INIT-0101 was already occupied.
- The support chain INIT-0102..INIT-0111 now defines the RPG Maker MZ UIUX lane.
- INIT-0102 is DONE: `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md` locks the exact MCP/skills pack, MCP-vs-skill boundary, item mapping, usage checklist, and anti-patterns.

## What remains
- Execute INIT-0103-A to consolidate FastJobCrawler game mechanics into an implementable product interface blueprint.
- Execute INIT-0103..INIT-0108 before any serious playable prototype implementation.
- Keep the phase 10 implementation freeze and consent boundaries explicit until EVO-MASTER says otherwise.

## Blockers
- `INIT-0101` from the RPG Maker MZ bundle collides with the existing `INIT-0101-command-reference-documentation.md`, so no second INIT-0101 tracker file was added.
- The repository still contains legacy branch collisions (`INIT-0042`, `INIT-0072`, `INIT-0026`) that must be treated as historical exceptions only.

## Next prompt
- Execute `INIT-0103-A`: consolidate the space/time/objects/actions/rules/skill/chance mechanics into a repo-native product interface blueprint.

## Validation snapshot
- Last full repository validation recorded in tracking before this governance repair proposal: `python dev.py validate` -> 2197 tests OK + UI bundle build OK + smoke check OK.
