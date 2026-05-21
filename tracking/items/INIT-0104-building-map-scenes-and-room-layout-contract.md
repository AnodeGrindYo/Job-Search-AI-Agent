# INIT-0104 - Command-center map, scenes and room layout contract

## Metadata

- Status: DONE
- Phase: support / RPG Maker MZ agentic command-center track
- Branch: dev
- Depends on: INIT-0103
- Commits: e637dcb, 241c1f7
- Related docs:
  - `tracking/items/EVO-MASTER.md`
  - `docs/evolution/16_phase10_rpg_maker_mz_uiux_skill_map.md`
  - `docs/evolution/17_phase10_rpg_maker_mz_industrial_agentic_gameplay_contract.md`
  - `docs/evolution/18_phase10_rpg_maker_mz_prompt_catalog_addendum.md`
  - `docs/evolution/19_phase10_rpg_maker_mz_product_interface_blueprint.md`
  - `docs/evolution/20_phase10_rpg_maker_mz_command_center_floor_plan.md`
  - `docs/design/fastjobcrawler_agentic_command_center_gameplay_spec.md`
  - `docs/design/fastjobcrawler_rpg_maker_mz_agentic_uiux_direction.md`

## Scope

- Define a compact command-center map for the RPG Maker MZ prototype lane.
- Represent Lobby / Status Hall, Strategy Room, Campaign Control Room, Agent
  Operations Room, Pipeline Floor, Exception Review Room, Observability Room,
  Proof Archive, and Consent and Safety Room.
- Define room rectangles, doors, event ids, collision/passability rules,
  transfer policy, and the first-pass route.
- Prepare an implementation-ready map contract for later RPG Maker MZ work.

## Out of scope

- No RPG Maker project files, maps, plugins, events, scripts, tilesets, or
  product code in this item.
- No recruitment-agency building framing.
- No quest-board-first room.
- No CV forge as the main loop.
- No large decorative map that cannot be prototyped quickly.

## Acceptance criteria

- [x] Exact grid/coordinate contract exists.
- [x] Event list exists for every room.
- [x] Collision and passability rules are explicit.
- [x] The first route is testable in less than 3 minutes.
- [x] Handoffs to INIT-0105, INIT-0106, and INIT-0109 are explicit.

## Work completed

- Added `docs/evolution/20_phase10_rpg_maker_mz_command_center_floor_plan.md`.
- Locked the map name `MZ_MAP_COMMAND_CENTER_01`, recommended size 39x29,
  player start, coordinate system, and room rectangles.
- Defined a central Status Hall -> Pipeline Floor -> Proof Archive spine with
  adjacent Strategy, Campaign Control, Agent Operations, Exception Review,
  Observability, and Consent/Safety rooms.
- Added stable event ids for consoles, boards, dry-run launch, real-run lock,
  pause/resume, batch preflight, exception queue, batch rule application,
  learning feedback, proof pack, consent gate, and journal/ticker.
- Defined passability, collision, transfer, forbidden layout drift, and
  downstream handoff rules.

## Verification notes

- `git diff --check -- docs/evolution tracking/items memories/session/evo-progress.md`
- `.\.venv\Scripts\python.exe scripts\validate_tracking_governance.py`
- Product tests were not run because this is a docs/tracking-only contract item.

## Follow-up

- Next executable prompt: `INIT-0105-A - define command-center agent characters, roles, and dialogue contract`.
- Do not execute `INIT-0109-A` until INIT-0105 through INIT-0108 constraints are
  handled or `EVO-MASTER.md` explicitly changes the authority.

## Prompt executable

```markdown
ITEM: INIT-0104-A - define compact FastJobCrawler agentic command-center floor plan
BRANCH: dev
Use RPG Maker MZ MCP server and 2D Game Development.
Define the compact building map for campaign supervision, agent operations, pipeline monitoring and batch exception review. No quest-board-first layout.
```
