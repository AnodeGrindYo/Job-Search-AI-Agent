# INIT-0105 - Agents, operators, NPCs and dialogue contract

## Metadata

- Status: DONE
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0103, INIT-0104
- Commits: e637dcb, fb42585
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md`
  - `docs/evolution/17_phase10_rpg_maker_mz_industrial_agentic_gameplay_contract.md`
  - `docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md`
  - `docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md`
  - `docs/evolution/20_phase10_rpg_maker_mz_command_center_floor_plan.md`
  - `docs/evolution/21_phase10_rpg_maker_mz_agent_dialogue_contract.md`
  - `docs/design/fastjobcrawler_agentic_command_center_gameplay_spec.md`
  - `docs/design/fastjobcrawler_rpg_maker_mz_agentic_uiux_direction.md`

## Scope

- Define characters as visual agents, operators, assistants, safety stewards,
  and archive stewards.
- Define the Player Operator as the human supervisor of campaigns and policies.
- Define concise dialogue rules for status, blockers, exception batches,
  consent, proof, throughput, and next best action.
- Give each agent a capability, queue, useful state set, and supervision role.

## Out of scope

- No RPG Maker actors, sprites, events, facesets, plugins, scripts, maps,
  assets, or product code.
- No classic job-search quest-giver NPCs.
- No long decorative dialogue.
- No character framing that replaces automation with manual job-by-job work.

## Acceptance criteria

- [x] Every visible character category maps to a pipeline capability or command
  center function.
- [x] Each primary dialogue explains a useful state, queue, risk, action, proof,
  or consent boundary.
- [x] The contract forbids manual job-search NPC quests.
- [x] First-slice dialogue baselines exist for INIT-0109.
- [x] Handoffs to INIT-0106, INIT-0107, INIT-0108, and INIT-0109 are explicit.

## Work completed

- Added `docs/evolution/21_phase10_rpg_maker_mz_agent_dialogue_contract.md`.
- Locked character categories: Player Operator, Visual Agent, Console
  Assistant, Safety Steward, and Archive Clerk.
- Defined the visual agent roster for source discovery, crawl, candidate
  promotion, qualification, company intelligence, CV generation, letter writing,
  preflight, sending, follow-up, response detection, proof archive, and
  learning.
- Mapped agents to rooms from the INIT-0104 floor plan.
- Defined dialogue principles, state grammar, required first-slice dialogue
  intents, implementation-ready sample lines, forbidden dialogue drift, and
  reserved state names for later switch/variable mapping.

## Verification notes

- `git diff --check -- docs/evolution tracking/items memories/session/evo-progress.md`
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`
- Product tests were not run because this is a docs/tracking-only contract item.

## Follow-up

- Next executable prompt: `INIT-0106-A - define campaign, batch, exception HUD and notification contract`.
- Do not execute `INIT-0109-A` until INIT-0106 through INIT-0108 constraints are
  handled or `EVO-MASTER.md` explicitly changes the authority.

## Prompt executable

```markdown
ITEM: INIT-0105-A - define agent/operator character and dialogue contract
BRANCH: dev
Use Game Mechanics Designer, Game Design Framework and 2D Game Development.
Define visual agent roles and concise system dialogues for industrial campaign supervision. No manual job-search NPC quests.
```
