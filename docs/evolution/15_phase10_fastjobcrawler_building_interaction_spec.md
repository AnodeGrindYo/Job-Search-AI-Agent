# 15 - Phase 10 FastJobCrawler building interaction specification

## 1. Status and scope

| Field | Value |
|-------|-------|
| Document type | Planning and interaction contract |
| Status | DRAFT, grounded in current tracking |
| Produced | 2026-05-19 |
| Runtime scope | Future Godot top-down building client |
| API scope | Planned game-facing facade plus current local/admin API context |
| Implementation scope | None |

This document defines the first playable FastJobCrawler building as a top-down interaction space.
It translates the current tracking, API bridge contracts, screen inventory, and game-facing API plan
into a concrete room-by-room gameplay surface.

It does not implement code, scaffold Godot files, add routes, unlock Tier 2 screens, or claim that
`/api/v1/game/*` already exists. The current tracking identifies `EVO-0091 - game state snapshot API`
as the active implementation authority, and the game-facing API is still a planned facade until those
items are executed.

The purpose is to prevent the future game work from drifting into decorative rooms, raw dashboards,
empty animations, or unsupported automation. Every visible gameplay element in the Tier 1 building
must be justified by one of these classes:

| Class | Meaning | Allowed in this document |
|-------|---------|--------------------------|
| Direct reflection | The UI represents a real backend state or record | Yes |
| Derived summary | The UI aggregates real backend state into a readable game concept | Yes |
| Safe command | The UI triggers a planned game-facing command that wraps existing backend behavior | Yes, only if consent and scope are respected |
| Honest placeholder | The UI represents a not-yet-live capability and says so clearly | Yes, only in degraded/stub/test states |
| Unsupported fiction | The UI suggests a capability that does not exist or bypasses consent | No |

The building is not a new screen tier. It is the spatial shell that contains the five locked Tier 1
screens:

- `qg`
- `quests`
- `forge`
- `campaigns`
- `journal`

No Tier 2 screen may appear as a room, door, stub, minimap destination, decorative sign, or locked
placeholder in the first playable building.

---

## 2. Source-of-truth references

This document is derived from these existing sources and must not override them:

| Source | What it controls here |
|--------|-----------------------|
| `tracking/items/EVO-MASTER.md` | Active authority, phase 17 status, implementation freeze for `EVO-0050` through `EVO-0065` |
| `tracking/items/EVO-0090-game-api-bridge-contract.md` | Two-layer API model and first building loop |
| `tracking/items/EVO-0091-game-state-snapshot-api.md` | Planned `GET /api/v1/game/state` snapshot shape |
| `tracking/items/EVO-0092-game-command-api.md` | Planned safe command endpoints |
| `tracking/items/EVO-0093-game-websocket-events.md` | Planned game event projection |
| `tracking/items/EVO-0094-game-session-consent-api.md` | Planned session and consent endpoints |
| `tracking/items/EVO-0095-game-bridge-contract-harness.md` | Contract-harness expectations |
| `tracking/items/EVO-0096-local-api-cli-parity-audit.md` | Local/admin API parity audit boundary |
| `tracking/items/INIT-0091-core-gameplay-resources-system-contract.md` | Resource semantics and anti-fake-gamification constraints |
| `tracking/items/INIT-0092-product-lexicon-microcopy-and-forbidden-jargon-contract.md` | Player-facing wording and forbidden backend jargon |
| `tracking/items/INIT-0093-pixel-art-production-bible-and-animation-budget-contract.md` | Pixel-art production and animation budget constraints |
| `tracking/items/INIT-0094-screen-by-screen-interaction-contract-and-states-matrix.md` | Screen mission, CTA, state, drill-down, and return-path contract |
| `tracking/items/INIT-0096-backend-to-fiction-gameplay-mapping-contract.md` | Truth-to-fiction mapping and placeholder honesty |
| `docs/evolution/09_phase10_godot_game_architecture.md` | Godot as client, Python backend as business engine |
| `docs/evolution/09b_phase10_http_bridge_contract.md` | Existing vertical-slice HTTP bridge view-model rules |
| `docs/evolution/09c_phase10_honest_local_launch_path.md` | Honest local launch states and degraded/stub modes |
| `docs/evolution/10_phase10_screen_gameplay_spec.md` | Original screen gameplay direction |
| `docs/evolution/10a_phase10_screen_inventory.md` | Tier 1/Tier 2/Tier 3 screen boundaries |
| `docs/evolution/10b_phase10_navigation_graph_and_state_map.md` | Shell navigation and Tier 1 graph |
| `docs/evolution/10c_phase10_screen_ownership_and_state_boundaries.md` | Per-screen responsibilities and minimal states |

The UI/UX structure in this document is inspired by a UI/UX Pro Max style workflow: explicit pattern,
style, color, typography, motion, accessibility, anti-patterns, and delivery checklist. The document
does not vendor that skill and does not add any dependency to the repository.

---

## 3. Building concept

The first playable FastJobCrawler location is an operational employment-engine building. The player
navigates a physical space where each room corresponds to a real product function:

| Room | Screen ID | Product function | Gameplay metaphor |
|------|-----------|------------------|-------------------|
| QG | `qg` | Global state, machine status, session overview | Control room |
| Quêtes | `quests` | Opportunity pipeline | Mission board and analysis office |
| Forge | `forge` | CV and application draft generation | Document workshop |
| Campagnes | `campaigns` | Application tracking and waves | Operations room |
| Journal | `journal` | Feedback, outcomes, events, learning signals | Archive and signal room |

The core player action is not to fill a dashboard. The player walks to a room, approaches a meaningful
object, and opens a focused overlay. The map provides orientation and embodiment; the overlays provide
clarity and action.

### Design-system pattern

| Dimension | Decision |
|-----------|----------|
| Product pattern | Interactive product demo plus real-time operational monitoring |
| Game pattern | Top-down building navigation with room-based interaction |
| UI pattern | Diegetic terminals plus clean overlay panels |
| Visual style | Dark pixel-art office, light sci-fi operational layer, restrained cybernetic accents |
| Data density | Medium in rooms, high only inside overlays |
| Trust posture | Honest local-first automation, no fake progress, no hidden sends |

### Emotional intent

The building should feel like a machine the player owns, not an institution judging them. Empty states,
low-yield periods, rejections, backend errors, and degraded mode must never shame the player. The tone
should communicate:

- the system is working for the player
- uncertain data is normal
- waiting states are normal
- rejection is an outcome signal, not a personal failure
- consent boundaries protect the player

---

## 4. Top-down floor plan

The building is a compact five-room layout. It should be navigable in under a few seconds and readable
without a tutorial.

```text
+------------------------------------------------------------+
| JOURNAL / ARCHIVES             | CAMPAGNES / OPS           |
| feedback, messages, signals    | waves, statuses, consent  |
|                                |                           |
+------------------------------- door -----------------------+
| QUETES / OPPORTUNITIES         | FORGE / DOCUMENTS         |
| mission cards, company detail  | CV, drafts, ATS scanner   |
|                                |                           |
+------------------------------- door -----------------------+
| QG / CONTROL ROOM                                          |
| global machine state, alerts, scan terminal, session status |
+------------------------------------------------------------+
```

### Room placement rationale

| Placement | Reason |
|-----------|--------|
| QG at bottom/entrance | The player starts at the operational overview before choosing a task |
| Quêtes adjacent to Forge | Opportunity review naturally leads to document preparation |
| Forge adjacent to Campagnes | Prepared documents naturally lead to campaign tracking |
| Journal adjacent to Campagnes | Outcomes and feedback follow application activity |
| Journal also visible from QG | The player should quickly understand that the machine produces traceable events |

### Door rules

| Door | Allowed |
|------|---------|
| QG to Quêtes | Yes |
| QG to Forge | Yes, but Forge empty/profile states must remain honest |
| QG to Campagnes | Yes |
| QG to Journal | Yes |
| Quêtes to Forge | Yes, contextual after selecting a mission |
| Forge to Campagnes | Yes, contextual after a draft exists or a build is queued |
| Campagnes to Journal | Yes, contextual after status changes or feedback |
| Any Tier 1 room to any Tier 1 room through global nav | Yes, per 10b |
| Any door to Tier 2 | No |

### Spatial behavior

The room shell and global navigation must agree. If the player uses a door, the shell transition is the
same logical route as selecting the destination from the Tier 1 global navigation. There must not be two
competing navigation models.

---

## 5. Shell, HUD, overlays

### Shell responsibility

The shell contains the building, global HUD, navigation, overlay stack, backend/degraded banner, and
startup state. It does not own room-specific logic.

| Shell element | Purpose | Data source |
|---------------|---------|-------------|
| Connection badge | Shows connected, degraded, or stub mode | Session/health/game snapshot |
| Machine status | Shows idle, active, stopping, degraded | `workflow` and `building` snapshot state |
| Quick counters | Active missions, prepared drafts, campaigns, feedback | Derived from `GET /api/v1/game/state` when available |
| Mini journal strip | Latest game-readable event | WebSocket `game` channel when available, snapshot notifications otherwise |
| Global nav strip | Routes between Tier 1 rooms only | Shell routing state |
| Modal stack | Confirmations, errors, detail panels | Shell-owned overlays |

### HUD rules

1. The HUD must be readable while the player walks.
2. The HUD must not cover the character or important interactables.
3. The HUD must not show raw IDs, HTTP codes, backend enum names, database terms, or stack traces.
4. The HUD must have a degraded/stub indicator when live backend data is not used.
5. The HUD must not pretend that a command succeeded before the backend confirms it.

### Overlay types

| Overlay | Opened from | Purpose | Close behavior |
|---------|-------------|---------|----------------|
| Room terminal panel | Any room terminal | Focused room action or data view | Return to same room state |
| Mission detail | Quêtes card board | Opportunity detail and next action | Return to Quêtes list |
| Company dossier | Quêtes detail | Tier 3 local drill-down | Return to selected mission |
| Build panel | Forge workbench | Select mission/document action | Return to Forge |
| Consent confirmation | Campagnes terminal or sensitive action | Explain permissions and limits | Return without side effect if cancelled |
| Messenger | Journal record | Tier 3 local drill-down | Return to Journal |
| Recoverable error | Any room | Explain failure and retry path | Return to previous state |

Overlays may be visually styled as in-world screens, but they are still UI surfaces. Their content must
be easier to read than pixel-art labels.

---

## 6. Room: QG

### Mission

QG lets the player understand the current state of the FastJobCrawler machine and launch safe high-level
activity without exposing backend complexity.

### Physical elements

| Element | Visual role | Interaction |
|---------|-------------|-------------|
| Main machine wall | Central operational status display | Opens machine snapshot overlay |
| Scan terminal | Compact terminal near the mission map | Triggers planned scan command when available |
| Alert board | Shows current attention items | Opens relevant room or notification detail |
| Session desk | Shows mode and consent status | Opens session/consent overlay |
| Floor map table | Visual summary of building functions | Opens navigation helper, not a Tier 2 map |
| Door markers | Physical paths to other Tier 1 rooms | Trigger shell navigation |

### Screen elements

| UI element | Meaning | Source |
|------------|---------|--------|
| Machine state | idle, active, stopping, degraded | `building.machine_state` / `workflow.status` |
| Player readiness | profile completeness and basic setup | `player.readiness` |
| Active missions | qualified openings count | `opportunities.qualified_count` |
| Prepared drafts | generated draft/document count | `applications.draft_count` or `forge` summary |
| Campaigns in flight | queued/sent/followup/responded applications | `applications` summary |
| Source coverage | scanner/source availability | `sources.coverage` |
| Latest notifications | bounded list of readable events | `notifications` |

### Primary CTA

`Start a scan` via the scan terminal.

Planned endpoint:

```text
POST /api/v1/game/commands/scan
```

Until `EVO-0092` is implemented, the object may exist only as an honest disabled control in design docs
or stub mode. It must not call raw admin endpoints from scene code.

### Secondary CTAs

| CTA | Destination/effect |
|-----|--------------------|
| Review missions | Navigate to `quests` |
| Prepare documents | Navigate to `forge` |
| Track campaigns | Navigate to `campaigns` |
| Read journal | Navigate to `journal` |
| Pause/resume machine | Planned `pause`/`resume` commands only after command API exists |

### State behavior

| State | Required presentation |
|-------|-----------------------|
| `loading` | Machine screen boots with visible progress, player can still see room shell |
| `empty` | Explain that no missions/campaigns exist yet and point to scan terminal |
| `ready` | Show metrics, current alerts, and door/CTA affordances |
| `warning` | Show partial information without blocking movement |
| `recoverable_error` | Show shell-owned error overlay and retry action |
| `degraded` | Show stub snapshot, degraded banner, and disabled write commands |
| `live_update` | Machine screen pulses once and mini journal receives one readable event |

---

## 7. Room: Quêtes

### Mission

Quêtes turns discovered and qualified job openings into readable mission cards.

### Physical elements

| Element | Visual role | Interaction |
|---------|-------------|-------------|
| Mission board | Main card wall | Opens mission list overlay |
| Analysis desk | Workstation for selected opportunity | Opens selected mission detail |
| Company screen | Organization context display | Opens `company_dossier` from selected mission |
| Qualification terminal | Safe command terminal | Triggers planned qualify command when available |
| Sorting trays | Visual grouping by phase | Non-essential display only unless filters are explicitly implemented later |

### Screen elements

| UI element | Meaning | Source |
|------------|---------|--------|
| Mission cards | Job openings | `opportunities.items` |
| Mission phase | evaluation, validated, discarded | Mapped opening status |
| Mission priority | normalized fit/relevance | Derived score, no raw backend name |
| Organization name | Company display name | Mapped company/opening data |
| Work mode | remote/hybrid/local where available | Opening data |
| Friction flags | missing info, low confidence, requires review | Derived summary |
| Next action | prepare, inspect, defer | State-based CTA |

### Primary CTA

`Qualify missions` from the qualification terminal.

Planned endpoint:

```text
POST /api/v1/game/commands/qualify
```

### Secondary CTAs

| CTA | Destination/effect |
|-----|--------------------|
| Inspect mission | Opens mission detail overlay |
| Open company dossier | Opens Tier 3 `company_dossier` local to Quêtes |
| Prepare a draft | Navigate to `forge` with selected mission context |
| Start campaign | Navigate to `campaigns` only if a valid application path exists |

### State behavior

| State | Required presentation |
|-------|-----------------------|
| `loading` | Mission board has visible loading cards, not a blank room |
| `empty` | Explain that no opportunities are available and point to QG scan terminal |
| `ready` | Cards are readable from overlay; room board shows count and phase clusters |
| `warning` | Mark low-confidence cards without blocking inspection |
| `recoverable_error` | Keep the room usable and show retry in overlay |
| `degraded` | Show clearly labeled sample cards only in stub/degraded mode |
| `live_update` | New card enters board through one brief highlight, not repeated blinking |

### Quêtes anti-slop rules

- Do not show `opening_id`, `job_opening_id`, parser names, source keys, or raw URLs as primary UI.
- Do not invent RPG rarity if the score does not map to a real backend value.
- Do not add swipe mechanics unless INIT-0094 explicitly locks them.
- Do not implement a standalone `map` or `scanner` screen from this room.

---

## 8. Room: Forge

### Mission

Forge lets the player generate and manage prepared CV/application drafts for selected missions.

### Physical elements

| Element | Visual role | Interaction |
|---------|-------------|-------------|
| Workbench | Main document-building station | Opens build panel |
| Document printer | Shows generation activity | Animated only while build is in progress |
| ATS scanner | Shows fit/readiness summary | Opens score/readiness explanation if data exists |
| Shelves | Prepared documents archive | Opens document list |
| Profile locker | Current player loadout/profile | Opens read-only profile summary at this phase |

### Screen elements

| UI element | Meaning | Source |
|------------|---------|--------|
| Player build profile | Current CV/profile state | `player` and CV profile data |
| Selected mission | Mission being prepared | Context from Quêtes or selected document |
| Prepared artifacts | Generated CVs/letters/drafts | `applications.drafts` / CV documents |
| Readiness/ATS summary | Derived quality/readiness indicator | Existing CV generation/scoring where available |
| Build status | idle/generating/ready/error | Command response or snapshot |
| Missing info prompts | Profile fields needed for better output | Derived from profile completeness |

### Primary CTA

`Build drafts` at the workbench.

Planned endpoint:

```text
POST /api/v1/game/commands/build-drafts
```

The command must not send applications. It may only prepare drafts/documents through existing safe
paths once `EVO-0092` exists.

### Secondary CTAs

| CTA | Destination/effect |
|-----|--------------------|
| Choose mission | Opens mission picker based on available missions |
| Review prepared artifact | Opens document summary, not full editor unless later scoped |
| Go to campaigns | Navigate to `campaigns` after a prepared artifact exists |
| Return to Quêtes | Navigate back with context preserved if possible |

### State behavior

| State | Required presentation |
|-------|-----------------------|
| `loading` | Workbench powers on and disables build action |
| `empty_profile` | Explain profile is missing/incomplete and disable build honestly |
| `empty_documents` | Show empty shelves and explain how to build a first draft |
| `ready` | Show profile summary, available missions, and prepared artifacts |
| `generating` | Printer/workbench animates; duplicate build action disabled |
| `warning` | Show low readiness or missing info without shaming the player |
| `recoverable_error` | Show retry path and preserve selected mission |
| `degraded` | Show sample artifacts clearly marked as stub data |
| `live_update` | New artifact appears on shelf with one short completion cue |

### Forge anti-slop rules

- Do not animate furniture unless the generation state requires it.
- Do not show a document as sent from Forge.
- Do not create a fake CV editor in this slice.
- Do not represent ATS/readiness as a moral grade. It is a tool signal.

---

## 9. Room: Campagnes

### Mission

Campagnes tracks application waves, statuses, followups, responses, and consent-sensitive operations.

### Physical elements

| Element | Visual role | Interaction |
|---------|-------------|-------------|
| Operations table | Main campaign board | Opens campaign list overlay |
| Status wall | Phase distribution | Opens status details |
| Consent terminal | Sensitive action control | Opens consent/session overlay |
| Followup calendar | Timing and due followups | Opens followup detail where supported |
| Dispatch console | Future sending boundary | Disabled unless a scoped, consented send path exists later |

### Screen elements

| UI element | Meaning | Source |
|------------|---------|--------|
| Campaign cards | Applications | `applications.items` |
| Campaign phase | preparation, queued, sent, interview, offer, no response, etc. | Mapped application status |
| Due followups | Followup schedule/status | Application/followup data when available |
| Response marker | Outcome received | Application response fields / feedback |
| Consent state | What automation is currently allowed | `GET /api/v1/game/consent` once implemented |
| Blockers | Missing draft, consent missing, backend unavailable | Derived state |

### Primary CTA

`Review campaigns` through the operations table.

For safe commands, the planned command surface includes pause/resume but not real send:

```text
POST /api/v1/game/commands/pause
POST /api/v1/game/commands/resume
```

Real application sending is explicitly out of scope here. A dispatch console can exist visually only as
a locked consent boundary. It must not call application-send routes directly from Godot.

### Secondary CTAs

| CTA | Destination/effect |
|-----|--------------------|
| Create campaign from prepared draft | Allowed only through existing safe backend path and bridge ownership |
| Update campaign status | Allowed only if scoped by bridge and current backend permissions |
| Inspect blockers | Opens readable explanation |
| Open journal | Navigate to `journal` after status changes or feedback |
| Review consent | Opens session/consent overlay |

### State behavior

| State | Required presentation |
|-------|-----------------------|
| `loading` | Campaign board loads with visible pending state |
| `empty` | Explain no campaigns exist and route to Quêtes/Forge |
| `ready` | Show campaigns grouped by phase with clear next actions |
| `in_progress` | Disable duplicate write action and show bounded progress |
| `warning` | Show consent missing, missing draft, or due followup without panic language |
| `recoverable_error` | Preserve campaign context and offer retry/back path |
| `degraded` | Show sample/stub campaigns and disable writes |
| `live_update` | Status card changes once; journal strip records the event |

### Campagnes anti-slop rules

- Do not imply that real applications can be sent silently.
- Do not bury consent state in settings.
- Do not expose raw application IDs, HTTP errors, or backend status strings.
- Do not use shame mechanics for rejection or silence.

---

## 10. Room: Journal

### Mission

Journal turns workflow activity, status changes, outcomes, and learning signals into a readable history.

### Physical elements

| Element | Visual role | Interaction |
|---------|-------------|-------------|
| Archive shelves | Historical records | Opens event list |
| Signal terminal | Feedback summary | Opens learning/outcome summary |
| Messenger console | Recruiter/message drill-down | Opens Tier 3 `messenger` where supported |
| Error ledger | Recoverable failures | Opens readable error history if available |
| Ticker line | Latest event | Non-blocking live event display |

### Screen elements

| UI element | Meaning | Source |
|------------|---------|--------|
| Event records | Game-readable workflow/application/source events | `notifications` and future `game` WebSocket projection |
| Feedback summary | Aggregated outcomes | Learning feedback summary |
| Recent outcomes | Response/rejection/interview/followup signals | Feedback records and applications |
| Message preview | Recruiter-related messages if supported | Tier 3 messenger data where available |
| Error explanations | Human-readable failures | Degraded/error translation layer |

### Primary CTA

`Review recent signals` through the signal terminal.

### Secondary CTAs

| CTA | Destination/effect |
|-----|--------------------|
| Open event detail | Opens event overlay |
| Open messenger | Opens Tier 3 `messenger` local to Journal |
| Go to campaign | Navigates to `campaigns` if event relates to a campaign |
| Retry source action | Not allowed unless a scoped command exists; otherwise route to QG/Quêtes |

### State behavior

| State | Required presentation |
|-------|-----------------------|
| `loading` | Archive terminal loads, no blank log panel |
| `empty` | Explain that history will appear after scans, drafts, and campaigns |
| `ready` | Show summary plus recent records |
| `warning` | Mark uncertain/partial signal as uncertain |
| `recoverable_error` | Show fallback and keep previous records if cached |
| `degraded` | Show stub records clearly labeled as test/degraded data |
| `live_update` | Append one event row and optionally pulse ticker once |

### Journal anti-slop rules

- Do not show raw logs as player-facing journal content.
- Do not stream high-frequency animation events.
- Do not create infinite scrolling noise as a substitute for useful feedback.
- Do not pretend to have recruiter messages unless the backend has a real message source or an honest placeholder state.

---

## 11. Shared interactables

All interactables must have three separate definitions:

1. Visual sprite or prop
2. Collision body if it physically blocks movement
3. Interaction zone if it can be activated

Collision and interaction are not the same thing. A player should collide with the desk, but interact
with the usable side of the desk.

| Interactable class | Used in | Default action | API/status binding |
|--------------------|---------|----------------|--------------------|
| Door | All rooms | Navigate to target Tier 1 room | Shell router only |
| Terminal | QG, Quêtes, Forge, Campagnes, Journal | Open focused overlay or trigger safe command | Game facade or bridge view model |
| Board | QG, Quêtes, Campagnes | Open list/detail overlay | Snapshot/list data |
| Workbench | Forge | Build/prepare action | Planned `build-drafts` command |
| Consent console | QG, Campagnes | Review/update consent | Planned session/consent API |
| Archive shelf | Journal | Open event/history list | Snapshot notifications/feedback API |
| Alert marker | QG/HUD | Open relevant issue | Notifications/degraded state |
| NPC/fixed operator | Optional ambience | Dialogue/help only | No backend mutation unless scoped later |

### Interaction affordance rules

| State | Visual affordance |
|-------|-------------------|
| Available | Small outline, icon, or short label on proximity |
| Disabled | Same object remains visible but label explains why disabled |
| Busy | Object animates only if it represents active work |
| Error | Object shows stable warning state, not rapid blinking |
| Degraded/stub | Object label states degraded/stub mode clearly |

### Input rules

This document does not lock controller support, but every interactable must be definable with a simple
`move + interact + back` grammar:

| Intent | Required control concept |
|--------|--------------------------|
| Move | Directional movement |
| Interact | Single primary action |
| Back/close | Single back action |
| Navigate overlay | Keyboard/mouse focus path, later controller path if scoped |

---

## 12. Collision and hitbox contract

Collision is mandatory for the building to feel like a game rather than a background image.

### Blocking collisions

The player must not pass through:

- exterior walls
- interior walls
- desks
- terminals
- machines
- boards
- shelves
- large chairs or fixed chairs
- fixed NPCs
- closed or decorative doors
- room dividers
- large cables, server racks, or archive blocks if drawn as physical obstacles

### Non-blocking elements

The player may walk through or under:

- floor decals
- soft light cones
- subtle screen glow
- small cable decals that are drawn as flat floor details
- particles and non-physical VFX
- HUD projections that are not part of the floor scene

### Hitbox rules

| Rule | Requirement |
|------|-------------|
| Static blockers | Must use static collision shapes matching the visible footprint |
| Interaction zones | Must be separate from blockers and placed on the usable side |
| Door zones | Must trigger navigation only after intentional overlap plus interact, unless later UX testing approves auto-transition |
| Desk zones | Must not trap the player between collision and interaction zone |
| NPC zones | Must block movement if the NPC is visually fixed; interaction zone faces the player path |
| Animated props | Collision must remain stable unless the object is a real door/opening object |
| Camera edges | Must not hide collisions or interact prompts behind HUD |

### Validation examples

| Test | Expected result |
|------|-----------------|
| Walk into every wall | Player stops cleanly |
| Walk into every desk | Player stops cleanly and does not jitter |
| Approach terminal from usable side | Interaction prompt appears |
| Approach terminal from blocked side | Collision works; prompt does not appear unless still sensible |
| Door transition | Target Tier 1 room loads and back/return path remains valid |
| Overlay open near wall | Closing overlay returns player to same position safely |
| Busy animation | Collision does not move with decorative frames |

---

## 13. API-to-room mapping

The preferred future game client path is the planned game-facing API facade. Current local/admin routes
remain important context and may feed the facade, but Godot should not become coupled to every backend
route.

### Planned game-facing facade

| Endpoint/event | Building representation | Room(s) |
|----------------|-------------------------|---------|
| `GET /api/v1/game/state` | Full compact building snapshot | Shell, all rooms |
| `POST /api/v1/game/commands/scan` | Start scan from scan terminal | QG, Quêtes context |
| `POST /api/v1/game/commands/qualify` | Qualify/recompute mission board | Quêtes |
| `POST /api/v1/game/commands/build-drafts` | Build documents at workbench | Forge |
| `POST /api/v1/game/commands/pause` | Pause local machine safely | QG, Campagnes |
| `POST /api/v1/game/commands/resume` | Resume local machine safely | QG, Campagnes |
| `GET /api/v1/game/session` | Launch/session state | Shell, QG |
| `PUT /api/v1/game/session` | Update game-only preferences | QG/session overlay |
| `GET /api/v1/game/consent` | Automation/send permission state | QG, Campagnes |
| `PUT /api/v1/game/consent` | Update consent explicitly | Consent overlay |
| WebSocket `game.state.changed` | Refresh snapshot and HUD | Shell/all rooms |
| WebSocket `game.scan.started` | Animate scanner/machine state | QG |
| WebSocket `game.scan.completed` | Add result notification | QG, Journal |
| WebSocket `game.opportunity.found` | Add mission card | Quêtes, HUD |
| WebSocket `game.draft.created` | Add artifact to Forge | Forge, Journal |
| WebSocket `game.application.status_changed` | Update campaign card | Campagnes, Journal |
| WebSocket `game.machine.degraded` | Show degraded banner | Shell/all rooms |

### Current bridge context from existing docs

| Existing route family | Future room use | Boundary |
|----------------------|-----------------|----------|
| `/api/v1/dashboard` | QG metrics | Should feed game snapshot or bridge view model |
| `/api/v1/settings` | Engine/model availability | Should feed machine/session state |
| `/api/v1/qualification/*` | Quêtes cards and stats | Should be hidden behind mission language |
| `/api/v1/cv/profile` | Forge profile/loadout | Player-facing aliases only |
| `/api/v1/cv/documents` | Forge prepared artifacts | No raw IDs shown |
| `/api/v1/cv/generate` | Forge build action | Safe document generation only |
| `/api/v1/applications*` | Campagnes tracking | Consent-sensitive, no silent send |
| `/api/v1/learning/feedback*` | Journal signals | Outcome language, no raw logs |
| `/ws` | Future game event projection | No raw backend channels in scene scripts |

### Snapshot top-level consumption

| Snapshot key | Consumer |
|--------------|----------|
| `player` | Shell HUD, QG, Forge |
| `building` | Shell HUD, QG machine wall |
| `workflow` | QG, Campagnes, Journal |
| `opportunities` | Quêtes, QG counters |
| `applications` | Forge, Campagnes, QG counters |
| `sources` | QG scan status, Quêtes context |
| `notifications` | Shell mini journal, Journal |
| `degraded` | Shell degraded banner and disabled command rules |

---

## 14. State matrix

| Room | Loading | Empty | Ready | Warning | Write/busy | Recoverable error | Degraded | Live update |
|------|---------|-------|-------|---------|------------|-------------------|----------|-------------|
| QG | Machine boot state | No missions/campaigns | Metrics and alerts | Partial snapshot | scan/pause/resume if scoped | Shell overlay + retry | Stub snapshot, writes disabled | Machine pulse + mini journal |
| Quêtes | Placeholder cards | No opportunities | Mission cards | Low-confidence flags | qualify if scoped | Preserve board + retry | Stub cards labeled | New card highlight |
| Forge | Workbench loading | Missing profile/documents | Build interface | Missing info/readiness | generating | Preserve selected mission + retry | Stub artifacts labeled | Artifact completion cue |
| Campagnes | Board loading | No campaigns | Campaign groups | Missing consent/draft | create/update/pause/resume if scoped | Preserve selected campaign + retry | Stub campaigns, writes disabled | Status card update |
| Journal | Archive loading | No records | Signals and records | Uncertain/partial signal | None in Tier 1 | Keep cached records + retry | Stub records labeled | Append event row |

### Global state rules

1. `loading` must never be a blank black screen.
2. `empty` must always tell the player what can happen next.
3. `ready` must never require reading developer jargon.
4. `warning` must be non-punitive and specific.
5. `recoverable_error` must not crash the screen or lose navigation.
6. `degraded` must make stub/sample data obvious.
7. `live_update` must be low-frequency and meaningful.

---

## 15. Live event behavior

Live events are functional signals, not animation spam. The future `game` WebSocket channel should update
room state and small visual cues, while HTTP/snapshot remains the source for full state.

### Event handling rules

| Rule | Requirement |
|------|-------------|
| HTTP remains authoritative | After important events, the shell may refresh `GET /api/v1/game/state` |
| Events are compact | No raw backend payload dumps in Godot scene scripts |
| Events are typed | Only stable `game.*` event types drive UI state |
| Animation is bounded | One pulse/highlight per meaningful event |
| Journal records meaning | Human-readable event summary appears in Journal/mini strip |
| No high-frequency VFX stream | Animation frames must never be driven by WebSocket events |

### Visual event grammar

| Event | Allowed visual response |
|-------|-------------------------|
| Scan started | Scanner terminal begins restrained active loop |
| Scan completed | Scanner stops; QG alert board updates |
| Opportunity found | Quêtes board highlights one new card group |
| Draft created | Forge shelf receives one new artifact cue |
| Application status changed | Campagnes card changes phase marker |
| Machine degraded | Shell banner appears; affected terminals disable writes |
| State changed | HUD counters update calmly |

---

## 16. Degraded and stub mode behavior

Degraded mode is a first-class state, not a failure to hide. The building must remain navigable even when
the backend is absent, slow, or returning unexpected data.

### Degraded mode

| Behavior | Requirement |
|----------|-------------|
| Movement | Player can still walk through Tier 1 rooms |
| Read surfaces | Show last known state if safely cached, otherwise honest degraded placeholders |
| Write commands | Disabled unless the backend confirms availability |
| Labels | Clearly state that live backend data is unavailable |
| Recovery | Offer retry from shell or affected overlay |
| Tone | Calm, factual, non-accusatory |

### Stub/test mode

| Behavior | Requirement |
|----------|-------------|
| Purpose | Visual and interaction validation before live backend is ready |
| Data | Clearly labeled sample view models |
| Commands | Either disabled or routed to explicit stub responses |
| Evidence | Human-visible screenshots/videos must identify stub mode |
| Boundary | Stub mode must not be marketed as real automation |

### Consent-sensitive degraded behavior

If consent state cannot be read, any sensitive or write action must be treated as unavailable. The UI may
explain that the player needs a live local backend to review or update permissions.

---

## 17. Forbidden patterns

These are hard design failures for the first playable building:

1. Creating Tier 2 rooms, signs, doors, stubs, or placeholder scenes.
2. Letting the player walk through walls, desks, machines, boards, shelves, or fixed NPCs.
3. Making desks, boards, or furniture move as decorative animation.
4. Showing random blinking, full-screen glitching, or unrelated particle effects as fake activity.
5. Exposing raw backend names such as `opening_id`, `application_id`, `source_key`, `worker_status`,
   `payload`, `parser`, `HTTP 500`, `JSONResponse`, or stack traces.
6. Calling broad local/admin endpoints directly from scene scripts instead of respecting the bridge/facade.
7. Pretending `/api/v1/game/*` exists before the EVO items implement it.
8. Representing real application sending as available inside this building slice.
9. Hiding consent behind vague buttons or default-enabled automation.
10. Displaying raw logs as the Journal.
11. Using fake XP, fake loot rarity, fake success rates, or fake progress that is not derived from product state.
12. Creating a beautiful room with no meaningful interactables.
13. Creating an overlay that is only a backend table with renamed headings.
14. Allowing an overlay to trap the player without a clear back/close path.
15. Using rejection, silence, or low scores as humiliation mechanics.
16. Adding narrative world-building that obscures what the machine actually does.
17. Making UI text part of pixel-art textures unless INIT-0093 explicitly allows the exception.
18. Presenting sample/stub data without an obvious stub/degraded label.

---

## 18. Human-visible validation checklist

A downstream implementation of this building must pass this checklist before it can be called a playable
Tier 1 building.

### Scope validation

| Check | Pass condition |
|-------|----------------|
| Tier boundary | Only `qg`, `quests`, `forge`, `campaigns`, `journal` exist as navigable rooms |
| No Tier 2 leaks | No map/scanner/arena/laboratory/profile/agent-base room or stub appears |
| API honesty | UI does not claim planned `/api/v1/game/*` routes exist before implementation |
| Godot boundary | Scene logic does not own raw HTTP or business logic |
| Consent boundary | No real send path is exposed without explicit consent contract |

### Room validation

| Check | Pass condition |
|-------|----------------|
| QG | Player understands machine state and next useful action in under 10 seconds |
| Quêtes | Player can identify mission cards and open a mission detail |
| Forge | Player can understand what document/draft preparation means and when it is disabled |
| Campagnes | Player can distinguish draft/queued/sent/responded states without backend jargon |
| Journal | Player can read recent signals/events without raw log noise |

### Interaction validation

| Check | Pass condition |
|-------|----------------|
| Every room has a primary interactable | Yes |
| Every primary interactable has a defined state model | Yes |
| Every overlay has a close/back path | Yes |
| Every disabled action explains why | Yes |
| Every write/busy action disables duplicate activation | Yes |
| Every live update is meaningful and bounded | Yes |

### Collision validation

| Check | Pass condition |
|-------|----------------|
| Walls block movement | Yes |
| Desks block movement | Yes |
| Boards block movement | Yes |
| Machines block movement | Yes |
| Shelves block movement | Yes |
| Fixed NPCs block movement | Yes |
| Interaction zones are reachable | Yes |
| Closing overlays does not reposition or trap the player | Yes |

### UI/UX validation

| Check | Pass condition |
|-------|----------------|
| Text is readable | Overlay text is readable at target resolution |
| HUD is useful | HUD gives state without hiding the player |
| Pixel art remains clean | No baked-in tiny unreadable text |
| Motion is restrained | Animation communicates state, not decoration spam |
| Empty states are useful | Empty rooms explain next action |
| Errors are recoverable | Player gets retry/back path |
| Degraded/stub mode is obvious | No one can confuse sample data with live automation |
| Emotional safety | No shame, humiliation, or punitive language for low-yield periods |

### Final acceptance sentence

The first building is acceptable only if a non-developer can watch the character enter the building,
visit the five rooms, understand what each room does, and identify at least one useful next action in
each room without seeing backend jargon or being misled about unsupported automation.
