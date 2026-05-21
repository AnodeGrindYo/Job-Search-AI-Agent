# 20 - Phase 10 RPG Maker MZ command-center floor plan

## 1. Status and scope

| Field | Value |
|-------|-------|
| Document type | Map, scene, collision, and room layout contract |
| Status | Locked by INIT-0104-A |
| Track | RPG Maker MZ agentic command-center |
| Implementation scope | None |

This document converts the INIT-0103 product interface blueprint into a compact
RPG Maker MZ floor plan. It defines room geometry, player routes, interaction
zones, event names, transfer points, and passability rules.

This item is docs/tracking only. It does not create RPG Maker project files,
tilesets, maps, events, plugins, scripts, assets, or product code.

## 2. Map contract

The first command-center map must be one compact interior map named:

```text
MZ_MAP_COMMAND_CENTER_01
```

Recommended RPG Maker MZ map size:

```text
Width: 39 tiles
Height: 29 tiles
Tile size: RPG Maker MZ default
Player start: x=19, y=25, facing up
```

The player must understand the building in less than 3 minutes. The map must
use one central lobby, eight adjacent functional rooms, and one primary console
per room. No room may be framed as a quest board, CV forge, or single-offer
application station.

## 3. Coordinate system

Coordinates use RPG Maker tile coordinates, starting at the top-left corner:

```text
x: 0..38
y: 0..28
```

Walls occupy room boundaries. Doors are walkable openings. Consoles, counters,
server racks, archive shelves, glass partitions, and safety gates are
non-passable unless explicitly listed as interaction zones.

## 4. Room rectangles

| Room id | Room name | Rectangle | Door tiles | Primary console |
|---------|-----------|-----------|------------|-----------------|
| R01 | Lobby / Status Hall | x=13..25, y=18..27 | entry x=19,y=27; north x=19,y=17; west x=12,y=22; east x=26,y=22 | EVT_STATUS_HALL_BOARD |
| R02 | Strategy Room | x=2..12, y=18..27 | east x=12,y=22 | EVT_STRATEGY_DOCTRINE_CONSOLE |
| R03 | Campaign Control Room | x=26..36, y=18..27 | west x=26,y=22 | EVT_CAMPAIGN_BUILDER_CONSOLE |
| R04 | Agent Operations Room | x=2..12, y=9..17 | east x=12,y=13 | EVT_AGENT_STATUS_BOARD |
| R05 | Pipeline Floor | x=13..25, y=9..17 | south x=19,y=17; north x=19,y=8; west x=12,y=13; east x=26,y=13 | EVT_PIPELINE_THROUGHPUT_BOARD |
| R06 | Exception Review Room | x=26..36, y=9..17 | west x=26,y=13 | EVT_EXCEPTION_QUEUE_CONSOLE |
| R07 | Observability Room | x=2..12, y=1..8 | east x=12,y=5 | EVT_LEARNING_FEEDBACK_BOARD |
| R08 | Proof Archive | x=13..25, y=1..8 | south x=19,y=8; west x=12,y=5; east x=26,y=5 | EVT_PROOF_PACK_CONSOLE |
| R09 | Consent and Safety Room | x=26..36, y=1..8 | west x=26,y=5 | EVT_CONSENT_GATE_CONSOLE |

The vertical center stack is Status Hall -> Pipeline Floor -> Proof Archive.
This makes machine state, throughput, and evidence visible as the spine of the
building.

## 5. ASCII floor plan

Legend:

```text
# wall or blocked boundary
. walkable floor
D door / transfer opening
C primary console
B board / read-only display
S shelf / server / non-passable prop
P player start
```

Compact schematic, not a literal tile-by-tile export:

```text
#######################################
# OBSERVABILITY #   PROOF ARCHIVE   # CONSENT SAFETY #
# ....B.....D...#....S...C...S....D#....G...C.... #
# .........S....#.................S#....LOCK..... #
# .........S....D.................D#.............. #
# ..............#....S.........S...#.............. #
# ....C.........#........B.........#......B....... #
# ..............#........D.........#.............. #
############D#############D############D###########
# AGENT OPS    #    PIPELINE FLOOR    # EXCEPTION #
# ....B....D...#....B..B..B..B....D..#....Q...C.. #
# ....A....A...#....lane counters....#....Q...... #
# ....C........D.........C...........D....Q...... #
# ....A....A...#....S.........S.....#....B...... #
# .............#.........D..........#............ #
############D#############D############D###########
# STRATEGY     #   LOBBY / STATUS    # CAMPAIGN  #
# ....C....D...#........B........D...#....C...... #
# ....T........#....S.........S.....#....D....... #
# ....T........D........C...........D....R....... #
# .............#........P..........#....R....... #
# .............#...................#............ #
#######################################
```

`INIT-0109` may choose final tiles and decoration, but it must preserve this
functional adjacency unless the tracker explicitly changes the map contract.

## 6. Player route

The minimum route must be testable without menus and without hidden state:

1. Player starts in Lobby / Status Hall.
2. Player reads `EVT_STATUS_HALL_BOARD`.
3. Player enters Strategy Room and uses `EVT_STRATEGY_DOCTRINE_CONSOLE`.
4. Player enters Campaign Control Room and uses `EVT_LAUNCH_DRY_RUN_CONSOLE`.
5. Player enters Pipeline Floor and reads `EVT_PIPELINE_THROUGHPUT_BOARD`.
6. Player enters Agent Operations Room and reads `EVT_AGENT_STATUS_BOARD`.
7. Player enters Exception Review Room and uses `EVT_EXCEPTION_QUEUE_CONSOLE`.
8. Player enters Observability Room and reads `EVT_LEARNING_FEEDBACK_BOARD`.
9. Player enters Proof Archive and uses `EVT_PROOF_PACK_CONSOLE`.
10. Player enters Consent and Safety Room and reads `EVT_CONSENT_GATE_CONSOLE`.

This route must take less than 3 minutes on a first pass with placeholder
dialogue.

## 7. Required events

| Event id | Room | Type | Position guidance | First-slice behavior |
|----------|------|------|-------------------|----------------------|
| EVT_STATUS_HALL_BOARD | Lobby / Status Hall | read board | north wall or center desk | show machine state summary |
| EVT_STRATEGY_DOCTRINE_CONSOLE | Strategy Room | console | north/east wall | select one doctrine preset |
| EVT_CAMPAIGN_BUILDER_CONSOLE | Campaign Control Room | console | north wall | show campaign draft/budgets |
| EVT_LAUNCH_DRY_RUN_CONSOLE | Campaign Control Room | console | beside builder | start dry-run stub |
| EVT_LAUNCH_REAL_CAMPAIGN_CONSOLE | Campaign Control Room | locked console | visually gated | explain real run is locked |
| EVT_MACHINE_PAUSE_RESUME_CONSOLE | Campaign Control Room | control console | visible near exit | pause/resume stub state |
| EVT_AGENT_STATUS_BOARD | Agent Operations Room | read board | north wall | show active/blocked agents |
| EVT_PIPELINE_THROUGHPUT_BOARD | Pipeline Floor | read board | central spine | show counters by stage |
| EVT_BATCH_PREFLIGHT_CONSOLE | Pipeline Floor | console | near Campaign Control door | summarize blocked/risky batch |
| EVT_EXCEPTION_QUEUE_CONSOLE | Exception Review Room | console | north wall | group exceptions by reason |
| EVT_BATCH_RULE_APPLICATION_CONSOLE | Exception Review Room | console | beside queue console | apply one batch rule stub |
| EVT_LEARNING_FEEDBACK_BOARD | Observability Room | read board | north wall | show bottleneck/next action |
| EVT_PROOF_PACK_CONSOLE | Proof Archive | console | central archive desk | generate labelled stub proof |
| EVT_CONSENT_GATE_CONSOLE | Consent and Safety Room | locked console | behind visible safety gate | show consent locks |
| EVT_COMMAND_CENTER_JOURNAL_TICKER | Lobby / Status Hall | read board | south or west wall | show recent stub events |

Event names are stable identifiers for downstream work. Dialogues, sprites,
switches, variables, and API adapters are owned by later items.

## 8. Passability and collision rules

- Outer walls are non-passable.
- Room boundary walls are non-passable except listed door tiles.
- Consoles and boards are non-passable, front-facing interactables.
- Server racks, shelves, safety gates, archive shelves, and pipeline machinery
  are non-passable.
- Decorative floor markings are passable.
- Every primary console must have at least one adjacent walkable tile.
- Every room must have at least a 2-tile-wide navigable interior route.
- The center spine from Lobby to Pipeline Floor to Proof Archive must not be
  blocked by props.
- No interactable can require diagonal access.

## 9. Room implementation notes

| Room | Visual role | Layout note |
|------|-------------|-------------|
| Lobby / Status Hall | System overview | status board visible from entry, journal/ticker near start |
| Strategy Room | Doctrine planning | small planning room, two policy desks, no application list |
| Campaign Control Room | Campaign launch/control | builder, dry-run, real-run lock, pause/resume controls |
| Agent Operations Room | Autonomous capability supervision | agent status board plus small agent workstations |
| Pipeline Floor | Throughput spine | horizontal lanes and counters, visibly connected to campaign and archive |
| Exception Review Room | Batch human judgment | grouped queues, batch rule console, no one-by-one approval line |
| Observability Room | Learning and bottlenecks | charts/boards, quiet analysis layout |
| Proof Archive | Evidence and export | shelves and proof console, export states clearly gated |
| Consent and Safety Room | Real-world powers | gates, locks, consent console, warning signage |

## 10. Transfer policy

The first implementation should prefer one physical RPG Maker map with direct
doors over multiple map transfers. If performance or tileset constraints force
splitting later, transfer names must preserve the same room ids and event ids.

Allowed transfer identifiers if split later:

```text
TRANSFER_R01_TO_R02
TRANSFER_R01_TO_R03
TRANSFER_R01_TO_R05
TRANSFER_R05_TO_R04
TRANSFER_R05_TO_R06
TRANSFER_R05_TO_R08
TRANSFER_R08_TO_R07
TRANSFER_R08_TO_R09
```

## 11. Forbidden layout drift

- No quest board as the central hub.
- No CV forge as the central loop.
- No row of individual applications as the normal progress path.
- No maze or large decorative building that makes the operational flow hard to
  read.
- No real-send room that bypasses consent and dry-run gates.
- No hidden API effect behind a decorative event.
- No unexplained fictional resource that replaces the product concepts from
  INIT-0103.

## 12. Handoff to INIT-0105

INIT-0105 may place characters or NPC-like agents in these rooms, but their
dialogue must describe autonomous capabilities, queues, risk, and evidence. It
must not recast agents as manual quest givers.

## 13. Handoff to INIT-0106

INIT-0106 must derive HUD and overlay needs from these map surfaces:

- machine state from Lobby;
- campaign state from Campaign Control;
- pipeline counters from Pipeline Floor;
- agent workloads from Agent Operations;
- exception groups from Exception Review;
- proof and consent states from Proof Archive and Consent/Safety.

## 14. Handoff to INIT-0109

INIT-0109 must implement a safe playable stub from this map contract. Real
network, LLM, Sheets, email, webform, or personal data export effects remain
locked unless explicitly scoped by a later authority item.

## 15. Acceptance for INIT-0104

INIT-0104 is complete when:

- a compact command-center floor plan exists;
- all nine required rooms are represented;
- each room has one or more stable event ids;
- collision and passability rules are explicit;
- a first-pass route is testable in less than 3 minutes;
- downstream items have clear handoffs;
- the layout does not return to quest-board-first or single-application
  gameplay.
