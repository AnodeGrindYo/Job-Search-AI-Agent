# INIT-0106 - HUD, menus, overlays and notifications for industrial campaigns

## Metadata

- Status: DONE
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0103, INIT-0104, INIT-0105
- Commits: e637dcb, pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md`
  - `docs/evolution/17_phase10_rpg_maker_mz_industrial_agentic_gameplay_contract.md`
  - `docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md`
  - `docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md`
  - `docs/evolution/20_phase10_rpg_maker_mz_command_center_floor_plan.md`
  - `docs/evolution/21_phase10_rpg_maker_mz_agent_dialogue_contract.md`
  - `docs/evolution/22_phase10_rpg_maker_mz_hud_overlay_notification_contract.md`
  - `docs/design/fastjobcrawler_agentic_command_center_gameplay_spec.md`
  - `docs/design/fastjobcrawler_rpg_maker_mz_agentic_uiux_direction.md`

## Scope

- Define campaign, machine state, pipeline, exception, consent, proof, and next
  action HUD surfaces.
- Define menus for Campaign Control, Agent Board, Exception Queue, Proof
  Archive, and Consent/Effects.
- Define notifications by severity and required recovery routes.
- Define journal/ticker behavior for the first playable stub.
- Define demo/stub/locked/degraded semantics without creating runtime files.

## Out of scope

- No RPG Maker UI plugin, window class, common event, switch, variable, asset,
  map, or product code.
- No UI centered on selecting an individual job offer.
- No decorative visual feedback detached from campaign/pipeline state.
- No hidden consent or real-world effect.

## Acceptance criteria

- [x] HUD surfaces cover campaign, machine state, exceptions, consent, proof,
  throughput, and next action.
- [x] Batch actions are first-class in the exception menu.
- [x] Critical errors have explicit recovery targets.
- [x] Notifications distinguish info, warning, critical, and success.
- [x] Handoffs to INIT-0107, INIT-0108, and INIT-0109 are explicit.

## Work completed

- Added `docs/evolution/22_phase10_rpg_maker_mz_hud_overlay_notification_contract.md`.
- Locked HUD surface ids for machine status, campaign card, pipeline counters,
  exception badge, consent badge, next action, proof badge, and journal.
- Defined campaign, agent board, pipeline, exception queue, proof archive, and
  consent/effects menus.
- Reserved UI state names and notification ids for later mapping.
- Defined notification severities, required journal entries, overlay hierarchy,
  recovery rules, first-slice minimum UI, and forbidden UI drift.

## Verification notes

- `git diff --check -- docs/evolution tracking/items memories/session/evo-progress.md`
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`
- Product tests were not run because this is a docs/tracking-only contract item.

## Follow-up

- Next executable prompt: `INIT-0107-A - map API/workflow concepts to RPG Maker data, switches, variables, and events`.
- Do not execute `INIT-0109-A` until INIT-0107 and INIT-0108 constraints are
  handled or `EVO-MASTER.md` explicitly changes the authority.

## Prompt executable

```markdown
ITEM: INIT-0106-A - define campaign HUD, batch menus, overlays and notification contract
BRANCH: dev
Use Game Design Framework and 2D Game Development.
Design menus for campaign-first, batch-first, exception-based supervision. No one-application-at-a-time UX.
```
