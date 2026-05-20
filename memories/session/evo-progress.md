# Evolution Progress Memory

## Current state
- Current execution item: INIT-0102-A RPG Maker MZ skill map and execution rules
- Allowed execution branch: dev
- Current phase: support / RPG Maker MZ UIUX prototype preparation
- Historical branch to keep read-only: feature/init-0042-universal-onboarding

## What is done
- Phase 17 game API foundation is complete through EVO-0100.
- `/api/v1/game/session`, `/game/consent`, `/game/state`, `/game/commands/scan`, `/game/commands/qualify`, `/game/commands/build-drafts`, `/game/commands/pause`, `/game/commands/resume` are available as the game-facing facade.
- INIT-0101 remains the historical command reference documentation item.
- The RPG Maker MZ UIUX tracking bundle is integrated from INIT-0102 through INIT-0111 because INIT-0101 was already occupied.
- The support chain INIT-0102..INIT-0111 now defines the RPG Maker MZ UIUX lane.

## What remains
- Execute INIT-0102-A to lock the exact MCP/skills pack.
- Execute INIT-0103..INIT-0108 before any serious playable prototype implementation.
- Keep the phase 10 implementation freeze and consent boundaries explicit until EVO-MASTER says otherwise.

## Blockers
- `INIT-0101` from the RPG Maker MZ bundle collides with the existing `INIT-0101-command-reference-documentation.md`, so no second INIT-0101 tracker file was added.
- The repository still contains legacy branch collisions (`INIT-0042`, `INIT-0072`, `INIT-0026`) that must be treated as historical exceptions only.

## Next prompt
- Execute `INIT-0102-A`: inspect docs/tracking and produce the exact MCP/skills map for the RPG Maker MZ UIUX lane.

## Validation snapshot
- Last full repository validation recorded in tracking before this governance repair proposal: `python dev.py validate` -> 2197 tests OK + UI bundle build OK + smoke check OK.
