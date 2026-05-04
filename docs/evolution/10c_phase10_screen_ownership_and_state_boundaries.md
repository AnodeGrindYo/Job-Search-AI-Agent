# 10c — Phase 10 screen ownership and minimal state boundaries

## Status

| Field | Value |
|-------|-------|
| Item | INIT-0085-C |
| Status | FINAL |
| Produced | 2026-05-02 |
| Historical branch at time of writing | feature/init-0042-universal-onboarding (read-only history; do not reuse for new work) |
| Closes | INIT-0085 |
| Depends on | 09a_phase10_topology_and_ownership_contract.md |
| Depends on | 09b_phase10_http_bridge_contract.md |
| Depends on | 09c_phase10_honest_local_launch_path.md |
| Depends on | 10a_phase10_screen_inventory.md |
| Depends on | 10b_phase10_navigation_graph_and_state_map.md |
| Constraint guards | INIT-0090, INIT-0091, INIT-0092, INIT-0094, INIT-0096 |

---

## Purpose of this document

This document closes INIT-0085 by locking, for each of the five Tier 1 screens:

- the EVO item that owns its runtime surface
- what the screen is responsible for (and what it is not)
- its high-level data inputs and expected outputs
- the layer boundary (shell / screen / bridge / runtime / future item)
- its minimal authorized display states
- explicit handoffs to subsequent items
- what must not be re-defined or re-invented downstream

It does **not** duplicate content already locked in 10a (inventory), 10b (navigation graph
and state machine), or 09a/09b (autoload ownership, bridge contract).

It does **not** define interaction detail, CTA placement, animation, or microcopy. Those are
INIT-0094 and INIT-0092 territory.

It does **not** produce GDScript code. Implementation is EVO scope.

---

## Layer ownership reminder

Before the per-screen contracts, the layer split that applies to all screens:

| Layer | Owner | Scope |
|-------|-------|-------|
| Shell (outer container) | `game/scenes/shell/` + `app_runtime.gd` + `screen_router.gd` | Window, HUD strip, nav transitions, modal/overlay stack, degraded banner |
| Per-screen scene | Each `game/scenes/<screen>/` folder | Scene root, internal sub-panels, data binding to view models |
| Bridge | `api_client.gd` | HTTP calls, DTO → view model translation, typed error surface |
| Session state | `game_state.gd` | Derived current state visible to screens (resource values, active player ref) |
| Event bus | `event_hub.gd` | Typed signals between screens and autoloads |
| Future item | Named INIT or EVO item | Interaction detail, microcopy, assets, audio, Tier 2+ |

No screen owns a concern that belongs to another layer. Any violation is an anti-slop
failure.

---

## Screen ownership contracts

---

### Screen: QG (Quartier Général)

| Field | Value |
|-------|-------|
| Screen ID | `qg` |
| Display name | QG *(exact wording deferred to INIT-0092)* |
| Scene folder | `game/scenes/qg/` |
| EVO owner | EVO-0053 |
| Default entry | Yes — first screen after backend probe |

**Role**

QG is the operational command surface. It gives the player a current-state snapshot of their
prospection engine: how many active missions, how many qualified openings, what the crawler
is doing, whether the local model is available.

**Inputs (high level)**

| Data | Source (bridge call per 09b) | Game-facing alias (INIT-0092 will finalize names) |
|------|------------------------------|---------------------------------------------------|
| Operational snapshot | `GET /api/v1/dashboard` | Mission count, qualified count, response rate |
| Engine status | `GET /api/v1/settings` | Crawler state, model availability |

**Outputs / effects**

- Displays current engine snapshot to player (read-only surface at this phase)
- May emit a navigation event to `quests` or `campaigns` via contextual alert (see 10b §4)
- Does not mutate any backend state

**Layer boundary**

| Concern | Who owns it |
|---------|-------------|
| Nav strip, HUD bar, modal stack | Shell |
| Dashboard data fetch | `api_client.gd` (bridge) |
| Resource value display | `game_state.gd` holds derived values; QG scene reads them |
| Contextual forward navigation | QG scene emits request to `screen_router.gd` |
| Alert content and wording | INIT-0092 (microcopy) and INIT-0094 (interaction) |
| Crawler control actions | Out of scope at this phase — belongs to future item |

**Minimal display states**

| State | Trigger | Required behavior |
|-------|---------|-------------------|
| `loading` | Scene entered, data request in flight | Visible loading indicator; no blank window |
| `empty` | Data loaded; no active missions, no qualified openings | Non-blank placeholder; player-facing language (not "null" or "empty array") |
| `ready` | Data loaded with content | Dashboard populated; contextual alerts visible if present |
| `recoverable_error` | Bridge returns typed error mid-load | Error overlay (shell layer); screen does not crash |
| `degraded` | Shell in `degraded_ready` mode | Stub view model shown; degraded banner from shell |

**Out of scope at this phase**

- Crawler start/stop controls
- Mission creation from QG
- Historical trend charts
- Any Tier 2 widget or shortcut
- Any interaction detail beyond what is stated here

---

### Screen: Quêtes

| Field | Value |
|-------|-------|
| Screen ID | `quests` |
| Display name | Quêtes *(exact wording deferred to INIT-0092)* |
| Scene folder | `game/scenes/quests/` |
| EVO owner | EVO-0055 |
| Default entry | No |

**Role**

Quêtes is the opportunity pipeline surface. The player reviews job openings that have been
discovered and optionally qualified by the backend. Each opening is presented as an
opportunity card. From this screen the player can navigate to the forge to build a document
or launch a campaign.

**Inputs (high level)**

| Data | Source (bridge call per 09b) | Game-facing alias |
|------|------------------------------|-------------------|
| Pending openings | `GET /api/v1/qualification/queue` | Unreviewed mission cards |
| Qualified openings | `GET /api/v1/qualification/matched` | Active mission cards |
| Pipeline stats | `GET /api/v1/qualification/stats` | Counts by status tier |

**Outputs / effects**

- Displays opportunity cards to the player
- May open `company_dossier` drill-down (Tier 3 surface, local to this screen — see 10a/10b)
- May emit forward navigation to `forge` ("prepare document") or `campaigns` ("launch")
- Does not create or delete backend records at this phase

**Layer boundary**

| Concern | Who owns it |
|---------|-------------|
| Card list layout and paging | Quêtes scene |
| Backend opening data fetch | `api_client.gd` |
| Game-facing field aliases on cards | INIT-0092 (lexicon) and INIT-0096 (backend→fiction mapping) |
| `company_dossier` panel display | Quêtes scene (local drill-down owner) |
| Contextual forward navigation | Quêtes scene emits to `screen_router.gd` |
| Card interaction detail (swipe, tap zones, filters) | INIT-0094 |
| Qualification action (accept/reject mission) | Out of scope at this phase |

**Minimal display states**

| State | Trigger | Required behavior |
|-------|---------|-------------------|
| `loading` | Scene entered, data request in flight | Visible loading indicator |
| `empty` | No openings in either queue | Non-blank placeholder with player-facing message |
| `ready` | Cards loaded with content | Card list visible; contextual CTAs visible |
| `recoverable_error` | Bridge returns typed error | Shell error overlay; screen does not crash |
| `degraded` | Shell degraded mode | Stub cards shown; degraded banner from shell |

**Out of scope at this phase**

- Filtering, sorting, or search on the card list
- In-screen qualification actions (accept/reject/skip)
- Any detail beyond a card list with minimal contextual CTAs
- Any Tier 2 content

---

### Screen: Forge

| Field | Value |
|-------|-------|
| Screen ID | `forge` |
| Display name | Forge *(exact wording deferred to INIT-0092)* |
| Scene folder | `game/scenes/forge/` |
| EVO owner | EVO-0056 |
| Default entry | No |

**Role**

Forge is the document preparation surface. The player assembles or generates a tailored CV
document for a specific opening. It bridges the opening pipeline and the campaign launch
loop.

**Inputs (high level)**

| Data | Source (bridge call per 09b) | Game-facing alias |
|------|------------------------------|-------------------|
| Current CV profile | `GET /api/v1/cv/profile` | Player loadout / build profile |
| CV documents list | `GET /api/v1/cv/documents` | Prepared artifacts |
| Document generate trigger | `POST /api/v1/cv/generate` | Build action |

**Outputs / effects**

- Displays current player build profile and list of prepared documents
- Triggers document generation (write action via bridge)
- May emit forward navigation to `campaigns` after a build is queued
- Does not own campaign logic or application creation

**Layer boundary**

| Concern | Who owns it |
|---------|-------------|
| Profile and document list display | Forge scene |
| Backend fetch and generate calls | `api_client.gd` |
| Build profile field aliases | INIT-0092 and INIT-0096 |
| Build action trigger (UI control) | INIT-0094 |
| Post-build navigation to campaigns | Forge scene emits to `screen_router.gd` |
| CV editor or advanced profile editing | Out of scope at this phase |

**Minimal display states**

| State | Trigger | Required behavior |
|-------|---------|-------------------|
| `loading` | Scene entered, profile/documents fetching | Visible loading indicator |
| `empty_profile` | No profile found | Informative placeholder; generate disabled or prompted |
| `empty_documents` | Profile present, no documents yet | Placeholder with prompt to generate |
| `ready` | Profile and documents loaded | Build interface visible; contextual CTA to generate |
| `generating` | `POST /api/v1/cv/generate` in flight | Progress indicator; action disabled during flight |
| `recoverable_error` | Bridge error on fetch or generate | Shell error overlay; screen does not crash |
| `degraded` | Shell degraded mode | Stub profile and documents shown |

**Out of scope at this phase**

- Inline profile editing
- Multi-template selection beyond minimal variant
- Preview rendering of CV content
- History of past generations

---

### Screen: Campagnes

| Field | Value |
|-------|-------|
| Screen ID | `campaigns` |
| Display name | Campagnes *(exact wording deferred to INIT-0092)* |
| Scene folder | `game/scenes/campaigns/` |
| EVO owner | EVO-0057 |
| Default entry | No |

**Role**

Campagnes is the application tracking surface. The player sees ongoing and completed
application waves, can create a new application tied to an opening, and monitors status
transitions.

**Inputs (high level)**

| Data | Source (bridge call per 09b) | Game-facing alias |
|------|------------------------------|-------------------|
| Applications list | `GET /api/v1/applications` | Active and resolved campaigns |
| Application detail | `GET /api/v1/applications/{id}` | Single campaign card |
| Create application | `POST /api/v1/applications` | Launch new campaign |
| Update status | `PATCH /api/v1/applications/{id}` | Campaign status transition |

**Outputs / effects**

- Displays wave list with status badges
- Triggers application creation (write action via bridge)
- Triggers status transitions on existing applications
- May emit navigation to `journal` (contextual "see feedback" CTA)

**Layer boundary**

| Concern | Who owns it |
|---------|-------------|
| Application list and status display | Campagnes scene |
| Backend application CRUD calls | `api_client.gd` |
| Status transition labels (player-facing) | INIT-0092 (lexicon) and INIT-0096 |
| Status transition interaction (buttons, confirm dialogs) | INIT-0094 |
| Application creation trigger | Campagnes scene + bridge |
| Contextual forward navigation to journal | Campagnes scene emits to `screen_router.gd` |

**Minimal display states**

| State | Trigger | Required behavior |
|-------|---------|-------------------|
| `loading` | Scene entered, list fetching | Visible loading indicator |
| `empty` | No applications yet | Non-blank placeholder; CTA to start a campaign |
| `ready` | Applications loaded | Wave list visible; status badges readable |
| `in_progress` | Write action (create/update) in flight | Action indicator; action disabled during flight |
| `recoverable_error` | Bridge error | Shell error overlay; screen does not crash |
| `degraded` | Shell degraded mode | Stub application list shown |

**Out of scope at this phase**

- Bulk status transitions
- Campaign analytics or conversion rates
- Any recruitment-platform integration or deep-link from an external source

---

### Screen: Journal

| Field | Value |
|-------|-------|
| Screen ID | `journal` |
| Display name | Journal *(exact wording deferred to INIT-0092)* |
| Scene folder | `game/scenes/journal/` |
| EVO owner | EVO-0058 |
| Default entry | No |

**Role**

Journal is the feedback and outcome surface. The player reviews learning signals from
completed or ongoing applications — rejection reasons, response patterns, and aggregated
performance metrics. It is the "after-action" view of the prospection loop.

**Inputs (high level)**

| Data | Source (bridge call per 09b) | Game-facing alias |
|------|------------------------------|-------------------|
| Feedback summary | `GET /api/v1/learning/feedback/summary` | Aggregated signal overview |
| Feedback records | `GET /api/v1/learning/feedback` | Paginated recent outcomes |

**Outputs / effects**

- Displays feedback summary and recent outcome records (read-only surface at this phase)
- May open `messenger` drill-down (Tier 3 surface, local to this screen — see 10a/10b)
- Does not mutate backend state

**Layer boundary**

| Concern | Who owns it |
|---------|-------------|
| Feedback list and summary display | Journal scene |
| Backend feedback fetch | `api_client.gd` |
| Outcome field aliases (player-facing) | INIT-0092 and INIT-0096 |
| `messenger` panel display | Journal scene (local drill-down owner) |
| Interaction detail (thread navigation in messenger) | INIT-0094 |
| WebSocket-based live push | Deferred — 09b notes WebSocket as not used at this phase |

**Minimal display states**

| State | Trigger | Required behavior |
|-------|---------|-------------------|
| `loading` | Scene entered, data fetching | Visible loading indicator |
| `empty` | No feedback records yet | Non-blank placeholder; player-facing message |
| `ready` | Records loaded | Summary and list visible |
| `recoverable_error` | Bridge error | Shell error overlay; screen does not crash |
| `degraded` | Shell degraded mode | Stub summary and records shown |

**Out of scope at this phase**

- Live push / WebSocket updates (deferred post-slice)
- Feedback creation or editing from the player side
- Statistical charts or detailed analytics views

---

## Handoffs locked by this document

This section records what each downstream item inherits from this contract and must not
redefine.

| Downstream item | What it inherits from 10c | What it adds |
|-----------------|--------------------------|--------------|
| **INIT-0091** — resource system | `game_state.gd` holds resource values as typed properties; QG displays them | Resource derivation rules, formulas, and resource names |
| **INIT-0092** — product lexicon | Display names are deferred here ("exact wording deferred to INIT-0092") | Canonical player-facing names for all screen IDs, field aliases, status labels |
| **INIT-0094** — interaction contract | Minimal states per screen are defined here | Exact CTA placement, tap zones, interaction flows, empty/error content text |
| **INIT-0096** — backend→fiction mapping | Backend endpoints per screen are listed here | Game-facing aliases for every backend field visible to scene scripts |
| **EVO-0053** (QG) | Role, inputs, outputs, layer boundary, minimal states | GDScript implementation |
| **EVO-0055** (Quêtes) | Role, inputs, outputs, layer boundary, minimal states, `company_dossier` ownership | GDScript implementation |
| **EVO-0056** (Forge) | Role, inputs, outputs, layer boundary, minimal states | GDScript implementation |
| **EVO-0057** (Campagnes) | Role, inputs, outputs, layer boundary, minimal states | GDScript implementation |
| **EVO-0058** (Journal) | Role, inputs, outputs, layer boundary, minimal states, `messenger` ownership | GDScript implementation |
| **EVO-0052** (shell) | Layer ownership boundary table; QG is default entry screen | Shell scene implementation |

---

## What must not be redefined downstream

These facts are locked by INIT-0085 (A + B + C combined) and must not be overridden without
explicit tracking justification:

1. The five Tier 1 screen IDs: `qg`, `quests`, `forge`, `campaigns`, `journal`
2. Their scene folder targets (from 10a)
3. Their EVO owners (from 10a)
4. The navigation graph and shell state machine (from 10b)
5. The layer ownership split (shell / screen / bridge / runtime / future)
6. The four startup entry points and their behavioral consequences
7. `company_dossier` belongs to `quests` (local drill-down; not top-level nav)
8. `messenger` belongs to `journal` (local drill-down; not top-level nav)
9. `agent_base` is LOCKED — not referenced, not scaffolded, not named in any routing
10. No screen navigates itself — all navigation goes through `screen_router.gd`
11. No screen issues HTTP calls directly — all calls go through `api_client.gd`
12. Backend field names never appear in view model surface visible to scene scripts

---

## Anti-slop boundaries

| Boundary | What it prevents |
|----------|-----------------|
| Navigation vs. screen ownership | A screen knowing how to navigate to another is anti-slop; it emits requests to `screen_router` |
| Screen ownership vs. interaction detail | Stating a "Build" button exists is ownership; specifying tap zone size or animation is INIT-0094 |
| Screen ownership vs. microcopy | Stating a field exists is ownership; naming it in player language is INIT-0092 |
| Screen ownership vs. backend mapping | Naming the backend endpoint is ownership; aliasing every field is INIT-0096 |
| Minimal states vs. full state machine | Listing required states is ownership; specifying all transition triggers is INIT-0094 |
