# 19 - Phase 10 RPG Maker MZ product interface blueprint

## 1. Status and scope

| Field | Value |
|-------|-------|
| Document type | Product interface blueprint |
| Status | Locked for INIT-0103 |
| Runtime scope | Future RPG Maker MZ UI/UX prototype lane |
| API scope | Existing game-facing facade and current local/admin API context |
| Implementation scope | None |

This document turns the FastJobCrawler RPG Maker MZ UI/UX direction into an implementable product
interface blueprint. It defines what the player can understand, choose, trigger, and verify before any
map, asset, plugin, or playable slice is built.

It does not create RPG Maker maps, events, switches, assets, plugins, or code. It is an execution
contract for later items:

| Downstream item | Uses this document for |
|-----------------|------------------------|
| `INIT-0104` | room layout, scenes, transitions, interactables |
| `INIT-0105` | characters, NPC roles, dialogue limits |
| `INIT-0106` | HUD, menus, overlays, notifications, errors |
| `INIT-0107` | API-to-RPG Maker state, events, switches, variables |
| `INIT-0108` | assets, collision, hitboxes, animation rules |
| `INIT-0109` | playable vertical slice acceptance |
| `INIT-0110` | human-visible validation checklist |

## 2. Non-negotiable product rules

| Rule | Requirement |
|------|-------------|
| Backend truth | The local FastJobCrawler backend remains the source of truth. RPG Maker state is a view model, not persistence. |
| Consent first | No external action may happen without explicit consent, preview, and feedback. |
| Demo honesty | Demo, stub, and degraded data must be visibly labelled. |
| No fake progress | Progress, rarity, scores, and chance must be derived from real data or explicitly marked sample. |
| No raw backend UI | Player-facing text must not expose raw IDs, table names, parser names, stack traces, or HTTP jargon as primary UI. |
| No implementation drift | This lane prepares a prototype/interface; it does not unfreeze historical Godot implementation items. |

## 3. Core interface loop

The playable interface must follow one loop in every room:

```text
observe -> choose -> understand -> act -> feedback -> notification -> new state
```

| Step | Player question | Required UI answer | Testable condition |
|------|-----------------|--------------------|--------------------|
| Observe | What is happening here? | Room state, HUD signal, interactable affordance | A cold reader can name the room purpose in under 10 seconds. |
| Choose | What can I do next? | One primary action and bounded secondary actions | The primary CTA is visible and disabled actions explain why. |
| Understand | What will this affect? | Preview, consequence text, risk level, data source | Sensitive actions show consent/preflight before execution. |
| Act | Can I launch it safely? | Confirmed command, dry-run path, or disabled explanation | Duplicate activation is blocked while busy. |
| Feedback | Did it work? | Success, warning, blocked, degraded, or error result | The result is visible without opening developer logs. |
| Notification | What changed globally? | Toast, journal entry, badge, or room update | A durable record exists for meaningful state changes. |
| New state | What should I do now? | Updated room state and next-step routing | The player is not stranded after success, empty, or error states. |

## 4. Mechanic 1 - Space

Space is the primary navigation and comprehension mechanic. The building is a spatial index of product
capabilities.

| Spatial element | Product meaning | UI state/API use | Implementation rule |
|-----------------|-----------------|------------------|---------------------|
| Hall / QG | Session, readiness, machine overview | `GET /api/v1/game/state`, `GET /api/v1/game/session` | First safe room; always has route to consent and status. |
| Control machine | Worker and workflow status | `workflow`, `building`, pause/resume commands | Animated only when real machine state is active or explicitly stubbed. |
| Radar / Scanner | Source discovery and scan command | `sources`, `POST /api/v1/game/commands/scan` | Shows coverage/yield as signals, not decorative lights. |
| Quest board | Qualified openings and company context | `opportunities`, opening/company detail surfaces | Cards replace raw tables; every card can be inspected. |
| Forge | CV profile, drafts, document generation | `player`, `applications`, `POST /api/v1/game/commands/build-drafts` | Cannot imply sending; it prepares artifacts only. |
| Campaigns | Application tracking and sensitive sends | `applications`, consent state | Any external effect requires consent/preflight. |
| Journal | Notifications, outcomes, learning signals | `notifications`, feedback/application events | Not raw logs; human-readable event history. |
| Consent/settings room | Mode, permissions, automation boundaries | `GET/PUT /api/v1/game/consent` | Calm, explicit, never hidden in a vague menu. |

Spatial design must keep collision and interaction separate: walls, desks, boards, terminals, fixed NPCs,
and shelves block movement; reachable interaction zones open overlays or commands.

## 5. Mechanic 2 - Time

Time tells the player what is immediate, running, due, stale, or strategic.

| Time layer | Meaning | UI state/API use | UX rule |
|------------|---------|------------------|---------|
| Session time | Current mode, readiness, live/degraded status | session/state snapshot | Display in HUD and Hall/QG. |
| Machine time | Jobs running, paused, stopping, completed | workflow/building state, game commands | Busy state disables duplicate commands and shows progress honestly. |
| Professional time | follow-ups due, responses, freshness | applications, notifications, learning feedback | Due and stale states should guide action without shaming. |
| Strategic time | long-term coverage, skill gaps, proof history | summaries, journal, archives | Used for planning, not fake countdown pressure. |

No timer may imply real-world urgency unless it is backed by real follow-up dates, freshness metadata, or
an explicit local workflow state.

## 6. Mechanic 3 - Objects

Objects are product records translated into inspectable game props.

| Game object | Backend/product source | Main room | Required states | Allowed actions |
|-------------|------------------------|-----------|-----------------|-----------------|
| Player badge | profile, readiness, session | Hall/QG, HUD | incomplete, ready, degraded | inspect, route to missing info |
| Source signal | sources and scan summary | Radar | unknown, active, low-yield, error | inspect, scan if command available |
| Candidate signal | candidates/source review context | Scanner | pending, accepted, rejected, promoted | inspect, promote only if backend supports it |
| Quest card | opening + company summary | Quest board | new, qualified, review, blocked, stale | inspect, prepare draft, defer |
| Company dossier | company profile/enrichment | Quest board overlay | partial, enriched, stale | inspect, use as context |
| Document artifact | CV, letter, draft | Forge | missing, generating, ready, error | generate, inspect, route to campaign |
| Campaign file | application/campaign status | Campaigns | draft, queued, sent, followup_due, responded, blocked | dry-run, send if consented, follow up |
| Proof record | reporting/export artifact | Archives/Journal | available, partial, failed | preview, export if consented |
| Notification record | game notification/event | HUD/Journal | info, success, action_required, sensitive, error | inspect, route, dismiss when safe |

Object names may be playful, but inspection must expose the real product meaning in plain language.

## 7. Mechanic 4 - Actions

Actions are verbs that wrap real or planned product behavior.

| Action verb | Product operation | Risk level | Required gate | Feedback |
|-------------|-------------------|------------|---------------|----------|
| Scan | discover/update source data | local/network | command availability, mode, consent if required | started, completed, degraded, failed |
| Qualify | score or classify openings | local/LLM possible | command availability, model/readiness status | updated quest board and stats |
| Inspect | open readable detail | read-only | data availability | detail overlay or empty explanation |
| Prepare | generate CV/letter/draft | local/LLM possible | selected quest, profile readiness, LLM consent if needed | artifact created or missing-info warning |
| Promote | accept candidate/source/opening where supported | local mutation | backend support and confirmation | status changed and journal record |
| Dry-run | preview external send/export | safe preview | available draft/settings | issues list, no external effect |
| Send | external application/email action | external effect | explicit consent, preflight, confirmation | sent/blocked/error record |
| Follow up | follow-up message/action | external effect or local scheduled state | consent, cadence, max attempts | sent/scheduled/blocked record |
| Export/sync | produce proof or projection | external/local file/sheets | preview and consent | artifact path/result summary |
| Pause/resume | control local worker | local workflow control | active machine state | updated machine status |

Every write or external-effect action must have at least four visible states: available, disabled with
reason, busy, and result.

## 8. Mechanic 5 - Rules

Rules are the game design expression of product safety.

| Rule type | Locked behavior |
|-----------|-----------------|
| Consent | Sending, syncing, exporting, and LLM use must be previewed and confirmed when sensitive. |
| Action ownership | RPG Maker scenes do not own business logic; they call the facade/adapter defined by later items. |
| Degraded mode | Read surfaces can show last-known or sample data; writes are disabled unless backend availability is confirmed. |
| Errors | Errors are recoverable UI states with human text and optional folded technical details. |
| Concurrency | Only one conflicting machine action can run at a time; duplicate triggers are disabled. |
| Navigation | Every overlay has a back/close path returning to the same room context. |
| Language | Use product terms the player can understand; no backend table/enum vocabulary as primary text. |
| Emotional safety | Low score, rejection, silence, and partial profile states are signals, not punishment. |

## 9. Mechanic 6 - Competence

Competence is not fake XP. It is the player's operational readiness to run the job-search machine.

| Competence axis | Product source | UI expression | Unlock/effect |
|-----------------|----------------|---------------|---------------|
| Profile completeness | profile/CV data | badge, missing-info list | improves Forge readiness |
| CV structure | CV profile/documents | Forge readiness and artifact quality explanation | enables better draft generation |
| Skills fit | openings, CV/profile skills | quest card match explanation | improves prioritization, never excludes broad inclusion |
| Company context | company profile/enrichment | dossier confidence and freshness | improves preparation and interview context |
| Campaign discipline | applications/follow-up state | campaign board phases and due markers | guides follow-up actions |
| Interview prep | interview/learning feedback where available | Coach/Journal summaries | future P2 capability, not MVP blocker |
| Proof hygiene | reporting/export history | archive completeness | supports administrative evidence |

Competence feedback must answer "what can I improve?" instead of "what score am I worth?".

## 10. Mechanic 7 - Chance

Chance represents real uncertainty from the job market and local automation, not arbitrary randomness.

| Uncertainty | Real source | UI treatment | Forbidden treatment |
|-------------|-------------|--------------|---------------------|
| Source yield | crawl/source result counts | weak/strong signal, coverage trend | random treasure drops |
| Data quality | parser confidence, missing fields | confidence flags and review prompts | hidden fake certainty |
| Freshness | posting age, last checked | stale/fresh labels | urgency without date basis |
| Skill fit | derived score/evidence | match explanation | fantasy rarity detached from evidence |
| Response probability | application history/market feedback | cautious wording and learning signals | guaranteed outcome language |
| Network/model errors | backend health/settings | degraded/error state | decorative glitch spam |

Chance outputs must be inspectable. If the system cannot explain a confidence value, the UI must label it
as partial or unavailable.

## 11. Information channels

| Channel | Carries | Must not carry alone |
|---------|---------|----------------------|
| Spatial | where a capability lives, what is blocked/open | irreversible action consequence |
| Visual | state, priority, motion, warning, opportunity | detailed consent or error reason |
| Textual | action meaning, consequence, missing data, recovery | tiny baked-in pixel labels |
| Numeric | counts, readiness, freshness, due dates, confidence | fake scores without source |
| Sound/haptic | completion, warning, notification priority | only signal for critical info |
| Journal | durable event trail, outcomes, errors, next steps | raw logs or high-frequency noise |

Critical meaning must use at least text plus one other channel. Consent-sensitive meaning must use text in
a blocking or explicit preview surface.

## 12. Definition of done UX

A downstream implementation satisfies this blueprint only if:

- each room has one clear primary purpose and one primary interactable;
- each primary interactable maps to a facade command, readable state, or honest disabled state;
- each of the seven mechanics above is visible in at least one room or overlay;
- the loop `observe -> choose -> understand -> act -> feedback -> notification -> new state` can be
  demonstrated for scan, qualification, draft preparation, and at least one blocked sensitive action;
- consent-sensitive actions cannot be triggered without preview and confirmation;
- degraded/stub mode is visibly different from live mode;
- a non-developer can identify what changed after an action without reading backend logs.

## 13. Locked handoff to INIT-0104

`INIT-0104` must turn this blueprint into a compact room/layout contract. It may define maps, scenes,
doors, collisions, interactables, and room dimensions. It must not redefine the seven mechanics, the
consent model, or the source-of-truth boundary locked here.
