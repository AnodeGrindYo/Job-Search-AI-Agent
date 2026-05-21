# INIT-0103 - RPG Maker MZ product interface blueprint - industrial agentic correction

## Metadata

- Status: DONE
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0102
- Commits: 79d6ec2, e637dcb, pending
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md`
  - `docs/evolution/17_phase10_rpg_maker_mz_industrial_agentic_gameplay_contract.md`
  - `docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md`
  - `docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md`
  - `docs/design/fastjobcrawler_agentic_command_center_gameplay_spec.md`
  - `docs/design/fastjobcrawler_rpg_maker_mz_agentic_uiux_direction.md`

## Scope

- Consolidate the corrected product blueprint for the RPG Maker MZ lane.
- Define the RPG Maker prototype as a command center for autonomous agents.
- Replace offer/application as the central gameplay units with campaign, batch,
  policy, threshold, exception, agent, pipeline, and proof-pack units.
- Define the product loop as doctrine -> campaign -> dry-run -> pipeline
  supervision -> batch exceptions -> learning -> proof archive.

## Out of scope

- No playable prototype in this item.
- No product code, workflow route, RPG Maker map, plugin, asset, or runtime file.
- No main screen centered on a list of job offers.
- No normal-flow validation of applications one by one.

## Acceptance criteria

- [x] The blueprint explains that FastJobCrawler processes hundreds of
  applications per campaign.
- [x] All primary rooms are command-center oriented.
- [x] Human validation is batch/exception/policy-driven.
- [x] INIT-0104 and INIT-0109 receive corrected implementation instructions.
- [x] The next executable item starts from the corrected command-center
  blueprint, not the older manual quest-board framing.

## Correction notes

- INIT-0103 remains the historical product interface blueprint item, but its
  authority is now the industrial agentic correction.
- The corrected blueprint is `docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md`.
- The player supervises campaigns, agents, queues, risk, bottlenecks, and proof
  artifacts.
- Routine applications are processed by agents and batches. Human review is
  reserved for exceptions, ambiguity, blocked preflights, high-value targets,
  consent-sensitive operations, and policy conflicts.
- The track must continue through `INIT-0104-A` before any playable vertical
  slice prompt such as `INIT-0109-A`.

## Work completed

- Rebuilt the product interface blueprint around an agentic industrial command
  center.
- Locked the primary gameplay units as campaigns, batches, policies,
  thresholds, source groups, agent queues, exception queues, risk levels,
  throughput metrics, and proof packs.
- Defined the command-center rooms and their required interactables:
  Lobby / Status Hall, Strategy Room, Campaign Control Room, Agent Operations
  Room, Pipeline Floor, Exception Review Room, Observability Room, Proof
  Archive, and Consent and Safety Room.
- Added a concrete campaign view model with workflow budget names preserved from
  the existing FastJobCrawler workflow concepts.
- Added the required API/workflow mapping for `/game/session`, `/game/consent`,
  `/game/state`, `/game/commands/scan`, `/game/commands/qualify`,
  `/game/commands/build-drafts`, `/game/commands/pause`, `/game/commands/resume`,
  `candidate_generation`, `auto_apply`, `followup_dispatch`,
  `response_detection`, and `sheets_sync`.
- Added explicit handoffs to `INIT-0104` and `INIT-0109` so the next work starts
  from a compact command-center map and later a safe dry-run-only playable stub.

## Verification notes

- `git diff --check -- docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md tracking/items/EVO-MASTER.md tracking/items/INIT-0103-rpg-maker-mz-product-interface-blueprint.md memories/session/evo-progress.md`
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`
- Product tests were not run because this is a docs/tracking-only correction.

## Follow-up

- Next executable prompt: `INIT-0104-A - define compact command-center floor plan from agentic blueprint`.
- Do not execute `INIT-0109-A` until the corrected map, room layout, characters,
  HUD, API mapping, and assets/contracts have been handled or `EVO-MASTER.md`
  explicitly changes the authority.

## Prompt executable

```markdown
ITEM: INIT-0103-A - consolidate industrial agentic campaign-first product interface blueprint
BRANCH: dev
Use RPG Maker MZ MCP server, Game Mechanics Designer, Game Design Architect, Game Design Framework, Game Design Research.
Replace manual quest/job/application framing with agentic campaign-first command-center framing. Docs/tracking only. No code.
```
