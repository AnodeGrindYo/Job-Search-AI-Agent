# 09b — Phase 10 : HTTP Bridge Contract (INIT-0084-B)

## Status

| Field | Value |
|-------|-------|
| Item | INIT-0084-B |
| Status | FINAL |
| Produced | 2026-05-02 |
| Historical branch at time of writing | feature/init-0042-universal-onboarding (read-only history; do not reuse for new work) |
| Depends on | 09a_phase10_topology_and_ownership_contract.md |
| Constraint guards | INIT-0090, INIT-0092, INIT-0094, INIT-0096 |

---

## Scope

This document locks the contract between:

- `api_client.gd` (Godot 4 autoload, exclusive HTTP boundary inside the game)
- the Python FastAPI host (`src/app/server/`) running on localhost

It defines:

1. Bridge role and invariants
2. Transport and protocol
3. Endpoint surface for the current vertical slice only
4. View model transformation rules
5. Failure taxonomy (5 classes)
6. Fallback behavior per failure class
7. Bridge stub contract for test mode
8. Explicit interdictions
9. Scope boundary — deferred screens

Implementation details (concrete GDScript code, FastAPI route registration changes) are
deferred to EVO-0050 (game scaffold item).

---

## 1. Bridge role and invariants

`api_client.gd` is the **sole translation boundary** between the Python backend and the Godot
game. No other object in the game tree is allowed to emit HTTP calls.

### Role

- Issue HTTP requests to the local Python FastAPI host
- Receive raw JSON responses
- Parse and validate the response against the expected schema
- Return **typed GDScript view models** to callers — never raw dictionaries
- Emit a **typed error value** on every failure path — never `null` or a silent void

### Bridge invariants

1. The bridge communicates exclusively over HTTP loopback (`127.0.0.1` or `localhost`).
   There is no remote network call, no WebSocket use from Godot (at this phase), no IPC.
2. Every method on `api_client.gd` returns either a view model or a typed error.
   No method returns `null`. No method returns a raw `Dictionary`.
3. `api_client.gd` does not mutate `game_state.gd` directly.
   It returns view models to callers; callers decide whether to update state.
4. `api_client.gd` does not navigate. It does not call `screen_router.gd`.
5. No backend field identifier (e.g. `opening_id`, `application_id`, `company_id`,
   `source_key`, `job_opening_id`, `canonical_name`) appears in the view model surface
   visible to scene scripts. See Section 4 for game-facing aliases.
6. The bridge is stubable in test mode: when `visual_test_harness.gd` activates test mode,
   `api_client.gd` returns pre-loaded stub view models without issuing HTTP calls.
7. All timeouts, retry budgets, and error codes are encapsulated inside `api_client.gd`.
   Scene scripts receive only view models and typed errors; they never see HTTP status codes.

---

## 2. Transport and protocol

### Transport

| Property | Value |
|----------|-------|
| Scheme | HTTP (not HTTPS on loopback) |
| Host | `127.0.0.1` |
| Port | configured at game launch (default `8000`) |
| Base path | `/api/v1` (aligned with `ServerConfig.api_prefix`) |
| Encoding | UTF-8 JSON (`Content-Type: application/json`) |
| Auth | none (local process trust — same machine, single-user) |

### Heartbeat

Before issuing any data call, `api_client.gd` MAY probe `GET /health` to verify that the
Python host is reachable. This probe is not required per call; it is used:

- at game startup (bootstrap ready check)
- after a connection failure, before attempting a retry

The health endpoint returns `{"status": "ok"}` on success. Any other response or a network
error is treated as class-1 failure (see Section 5).

### Request format

All requests use standard HTTP verbs. Query parameters are URL-encoded.
Request bodies (for POST/PATCH) are JSON objects.

`api_client.gd` must not construct raw query strings by interpolating player-visible strings
into URL paths. Identifiers used in URL paths are internal integer IDs obtained from prior
view model calls — they are never typed manually by the player.

### Response envelope

All backend responses follow one of two shapes:

**Success with data:**
```json
{ "data": <object or array>, "total": <int>, "limit": <int>, "offset": <int> }
```
or for single-resource:
```json
{ "data": <object> }
```

**Error:**
```json
{ "error": "<human-readable message>", "code": "<MACHINE_CODE>" }
```

`api_client.gd` parses the envelope and extracts `data` before constructing the view model.
The `error` and `code` fields from the envelope are never surfaced to scene scripts directly —
they are translated to game-facing error descriptions (see Section 6).

---

## 3. Endpoint surface — vertical slice only

The vertical slice covers five screens: **QG**, **Quêtes**, **Forge**, **Campagnes**,
**Journal**. The bridge exposes exactly the calls needed for these five screens.

No bridge call is needed for: Carte, Arène, Laboratoire, Profil (carte contextuelle),
Agent Base. Those are locked out until INIT-0090 is proven.

### QG (Quartier Général)

QG is the home screen. It shows the player's current operational snapshot and engine state.

| Call | Backend endpoint | Notes |
|------|-----------------|-------|
| Load dashboard snapshot | `GET /api/v1/dashboard` | Machine metrics, cycle delta, coverage |
| Load engine status | `GET /api/v1/settings` | Ollama reachability, configured models |

QG uses these to populate:
- active mission count, qualified openings count, response rate
- crawler/worker state (idle, running, stopping)
- LLM availability (available/unavailable)

### Quêtes

Quêtes shows the pipeline of job openings awaiting review or already qualified.

| Call | Backend endpoint | Notes |
|------|-----------------|-------|
| Load pending openings | `GET /api/v1/qualification/queue` | Openings with status `discovered` |
| Load qualified openings | `GET /api/v1/qualification/matched` | Openings with status `qualified` |
| Load qualification stats | `GET /api/v1/qualification/stats` | Counts by status |

### Forge

Forge is the CV and document preparation space.

| Call | Backend endpoint | Notes |
|------|-----------------|-------|
| Load CV profile | `GET /api/v1/cv/profile` | Current profile (returns defaults if absent) |
| List CV documents | `GET /api/v1/cv/documents` | Paginated, filterable by opening |
| Generate CV | `POST /api/v1/cv/generate` | Requires opening internal ID + template |

### Campagnes

Campagnes tracks sent and in-progress applications.

| Call | Backend endpoint | Notes |
|------|-----------------|-------|
| List applications | `GET /api/v1/applications` | Filterable by status |
| Get application detail | `GET /api/v1/applications/{id}` | Single application with enrichment |
| Create application | `POST /api/v1/applications` | Requires opening internal ID |
| Update application status | `PATCH /api/v1/applications/{id}` | Status transition |

### Journal

Journal surfaces outcomes and learning signals.

| Call | Backend endpoint | Notes |
|------|-----------------|-------|
| Load feedback summary | `GET /api/v1/learning/feedback/summary` | Aggregated learning signals |
| List feedback records | `GET /api/v1/learning/feedback` | Paginated recent outcomes |

### Heartbeat

`GET /health` — used at startup and after failure recovery, not tied to any one screen.

---

## 4. View model transformation rules

`api_client.gd` translates raw backend JSON into typed GDScript view models.
These rules govern the translation layer.

### Rule V-1 — No backend field names in the view model surface

Backend field names that carry technical implementation meaning are never used in view model
property names exposed to scene scripts. The bridge is the exclusive renaming boundary.

| Backend field | Game-facing alias | Notes |
|--------------|-------------------|-------|
| `opening_id` / `job_opening_id` | `quest_ref` | Internal reference for Forge/Campagnes link |
| `application_id` | `campaign_ref` | Internal reference for status updates |
| `company_id` | `organization_ref` | Internal reference only |
| `source_key` / `source_id` | not exposed | Never surfaced to scenes |
| `canonical_name` | `organization_name` | Displayed name |
| `raw_title` / `normalized_title` | `mission_title` | Opening title in game language |
| `relevance_score` | `mission_priority` | Float 0–1 |
| `priority_score` / `fit_score` | `organization_priority` | Float 0–1 |
| `qualified_openings` | `active_missions` | Dashboard QG metric |
| `applications_started` | `campaigns_sent` | Dashboard QG metric |
| `responses_total` | `feedback_received` | Dashboard QG metric |
| `response_rate` | `engagement_rate` | Float 0–1 |
| `worker_status` / `state` | `engine_status` | Enum: idle/active/stopping |
| `status` (application) | `campaign_phase` | See phase mapping below |
| `status` (opening) | `mission_phase` | See phase mapping below |

### Rule V-2 — Status enumerations use game language

Application statuses are mapped to campaign phases:

| Backend status | Game phase |
|----------------|-----------|
| `draft` | `en_preparation` |
| `queued` | `en_file` |
| `applied` / `submitted` / `sent` | `envoyee` |
| `interview` | `entretien` |
| `offer` | `offre_recue` |
| `accepted` | `acceptee` |
| `rejected` | `sans_suite` |
| `withdrawn` | `retiree` |

Opening statuses are mapped to mission phases:

| Backend status | Game phase |
|----------------|-----------|
| `discovered` | `en_evaluation` |
| `qualified` | `validee` |
| `rejected` | `ecartee` |

### Rule V-3 — Pagination is abstracted

The bridge translates `{ data, total, limit, offset }` envelopes into a typed
`BridgePageResult` view model:

```
BridgePageResult {
  items: Array        # array of typed view models
  total: int
  page: int           # computed from offset / limit
  has_more: bool      # computed from total > offset + limit
}
```

Scene scripts receive `BridgePageResult`, never raw limit/offset values.

### Rule V-4 — Optional fields always have game-safe defaults

If a backend field is `null` or absent, the bridge substitutes a game-safe default:
- missing strings → empty string `""`
- missing floats → `0.0`
- missing bools → `false`
- missing arrays → `[]`

Scene scripts may always read view model properties without null checks.

### Rule V-5 — Scores are normalized to [0.0, 1.0]

All score fields received from the backend (relevance_score, fit_score, priority_score,
response_rate) are clamped to [0.0, 1.0] by the bridge before constructing the view model.

---

## 5. Failure taxonomy

The bridge recognizes exactly five failure classes. Every failure returned to a scene script
carries a `BridgeError` value with a `kind` field from this taxonomy.

### Class 1 — Backend unavailable

**Condition**: The Python host is unreachable. The HTTP connection is refused or times out at
the TCP level (before any HTTP response is received).

**Detection**: `ERR_CANT_CONNECT`, `ERR_CONNECTION_ERROR`, or equivalent Godot `HTTPRequest`
error codes.

**Bridge behavior**: Return `BridgeError { kind: BACKEND_UNAVAILABLE }` immediately.
Do not retry inline. Signal `event_hub.gd` with `engine_status_changed(UNAVAILABLE)`.

### Class 2 — Request timeout

**Condition**: The HTTP connection was established but no response was received within the
configured per-call timeout (default: 8 seconds for data calls; 3 seconds for health probe).

**Detection**: Godot `HTTPRequest` timeout expiry.

**Bridge behavior**: Return `BridgeError { kind: TIMEOUT }`. Log internally. Do not block the
scene. The scene receives the error and can offer a retry affordance.

### Class 3 — Invalid or unexpected payload

**Condition**: A 200 response was received but the JSON body does not conform to the expected
envelope structure, or required fields are absent and cannot be defaulted safely (Rule V-4).

**Detection**: JSON parse failure, or missing required top-level `data` key where one is
expected.

**Bridge behavior**: Return `BridgeError { kind: INVALID_PAYLOAD }`. Do not crash. Log the
raw response body internally (not surfaced to the player). This class indicates a backend
version mismatch or unexpected schema change.

### Class 4 — Backend-reported error

**Condition**: The backend returned a 4xx or 5xx HTTP status with a JSON error envelope
`{ "error": "...", "code": "..." }`.

**Detection**: HTTP status code >= 400 and a parseable error envelope.

**Bridge behavior**: Return `BridgeError { kind: BACKEND_ERROR, backend_code: <string> }`.
The `backend_code` is an internal code (e.g. `OPENING_NOT_FOUND`) used by the bridge only
for routing to the correct player-facing message. It is NOT exposed as a property of any
scene-visible view model.

### Class 5 — Version mismatch

**Condition**: The backend `GET /api/v1/settings` response returns a version string that
the game client considers incompatible (based on a minimum version check embedded in the game
at build time).

**Detection**: Explicit version comparison in `app_runtime.gd` during bootstrap. Only checked
once at startup, not on every call.

**Bridge behavior**: `app_runtime.gd` halts the bootstrap sequence and instructs
`screen_router.gd` to show a version-mismatch notice screen. This prevents any data call
from being issued. This is the only class where `app_runtime.gd` (not `api_client.gd`) owns
the response — because it occurs before the game loop starts.

---

## 6. Fallback behavior contract

### Principle

The fallback behavior is defined per screen and per failure class. The objective is:

- the vertical slice must remain navigable in every failure state
- the player always receives a readable, non-technical message
- no screen in the vertical slice may enter an unrecoverable blank state

This is a INIT-0090 hard constraint: failure states must not break the vertical slice gate.

### Player-facing message vocabulary

Scene scripts receive a `BridgeError` and choose a message from the game's own copy table
(defined in INIT-0092). The bridge does NOT produce player-facing strings.
`api_client.gd` produces machine errors; scenes produce human copy.

Examples of what players see (these are scene-layer responsibilities, not bridge output):
- Class 1: "L'atelier est hors ligne. Lance le moteur et reviens."
- Class 2: "Pas de réponse. Réessaie dans quelques instants."
- Class 3: "Les données ne sont pas lisibles. Vérifie la version."
- Class 4 (NOT_FOUND): "Cette mission n'existe plus."
- Class 4 (generic): "Une erreur s'est produite. Retente l'action."

No backend error message, HTTP status code, stack trace, or internal code is shown to the
player. Ever.

### Per-screen fallback behavior

**QG** (dashboard snapshot)
- Class 1 or 2: Show last cached snapshot if available; otherwise show zeroed metrics with
  engine status `UNAVAILABLE`. QG must never be blank.
- Class 3 or 4: Show zeroed metrics; offer manual refresh affordance.
- The game MUST remain fully navigable from QG even when backend is down.

**Quêtes** (opening pipeline)
- Class 1 or 2: Show last loaded page from memory cache if available; otherwise show empty
  state with offline notice. Disable fetch-next-page affordance.
- Class 3 or 4: Show empty state with retry affordance. Disable individual quest actions.
- Opening pagination state is preserved between calls; a failed page load does not reset
  previously loaded pages.

**Forge** (CV documents)
- Class 1 or 2: Show last known CV profile (cached); disable generate action.
- Class 3: Show profile with a "données peut-être obsolètes" notice; disable generate action.
- Class 4 (CV_PROFILE_MISSING): Show onboarding prompt (this is an expected backend state).
- Class 4 (OPENING_NOT_FOUND): Disable generation for that specific quest; do not block Forge.

**Campagnes** (applications)
- Class 1 or 2: Show last loaded application list; disable create and status-change actions.
- Class 3 or 4: Show last loaded list; mark affected campaign entry with an error badge.
- A failed status transition (PATCH) must not silently update `game_state`. The scene must
  wait for a successful bridge response before propagating a phase change.

**Journal** (feedback)
- Class 1 or 2: Show last loaded summary if cached; otherwise show empty state with offline
  notice.
- Class 3 or 4: Show empty state with retry affordance. Journal is read-only; no action is
  disabled except reload.

### Retry policy

- Manual retry: exposed as an affordance by the scene when a Class 1, 2, or 4 error is
  received. The player initiates the retry by tapping the affordance.
- Automatic retry: `api_client.gd` does NOT automatically retry failed calls inline.
  There is no backoff loop inside the bridge. Retry is always player-initiated via the scene.
- Health probe retry: `app_runtime.gd` MAY probe `GET /health` at a configurable interval
  (e.g. every 10 seconds) while the backend is UNAVAILABLE, to detect when it comes back
  online. When the probe succeeds, `event_hub.gd` fires `engine_status_changed(AVAILABLE)`
  and scenes refresh their stale data.

### Local action disabling

When Class 1 or 2 is active (backend unavailable or timed out):
- All write actions (generate CV, create campaign, update campaign phase) are disabled.
- Navigation between screens remains fully enabled.
- Read-only views show cached data with a visual indicator that data may be stale.

There is no "optimistic update" at this phase: no write action is applied locally before
backend confirmation.

---

## 7. Bridge stub contract (test mode)

When `visual_test_harness.gd` activates test mode, `api_client.gd` operates in stub mode.

### Stub mode rules

1. In stub mode, `api_client.gd` does NOT issue any HTTP call.
2. For each bridged call, `api_client.gd` returns a pre-configured stub view model or stub
   error from a stub registry.
3. The stub registry is populated by `visual_test_harness.gd` before test execution begins.
4. Scene scripts and autoloads cannot distinguish between stub mode and live mode from the
   view model type alone — the view model interface is identical.
5. Stub mode is activated only when `visual_test_harness.gd` sets the test-mode flag.
   It has zero effect when test mode is off (INIT-0084-A invariant for `visual_test_harness`).

### Stub registry interface

The stub registry must support:

- `register_success(call_name: StringName, view_model: Object)` — register a canned success
- `register_error(call_name: StringName, error: BridgeError)` — register a canned failure
- `clear()` — reset all registered stubs

Call names match the method names on `api_client.gd`
(e.g. `load_qg_snapshot`, `list_quests`, `list_campaigns`).

### Test isolation

In test mode, `api_client.gd` must not access the filesystem, the network, or `game_state.gd`
as a side effect. All outputs must be deterministic from the registered stubs.

---

## 8. Explicit interdictions

These are hard prohibitions. Violating any of them is an architecture regression.

| # | Interdiction |
|---|-------------|
| I-1 | Scene scripts (`qg_scene.gd`, `quests_scene.gd`, etc.) MUST NOT issue `HTTPRequest` nodes directly. All HTTP goes through `api_client.gd`. |
| I-2 | `api_client.gd` MUST NOT return raw `Dictionary` objects to scene scripts. All outputs are typed view models or typed errors. |
| I-3 | Backend field names (e.g. `opening_id`, `application_id`, `canonical_name`, `source_key`) MUST NOT appear in any view model property visible to scene scripts. |
| I-4 | HTTP status codes (200, 404, 500, etc.) MUST NOT be tested or branched on in scene scripts. Scene scripts branch on `BridgeError.kind` and view model types only. |
| I-5 | Player-facing error copy MUST NOT originate from `api_client.gd`. The bridge produces machine errors; scenes produce human copy from the INIT-0092 copy table. |
| I-6 | Business rules (qualification logic, scoring, status transition legality) MUST NOT be duplicated in `api_client.gd` or in scene scripts. They live in the Python backend. |
| I-7 | `api_client.gd` MUST NOT modify `game_state.gd` directly. It returns values; callers decide whether state changes. |
| I-8 | `screen_router.gd` MUST NOT trigger HTTP calls. Navigation and data fetching are independent. |
| I-9 | Automatic inline retry loops MUST NOT be introduced inside `api_client.gd`. Retry is always player-initiated. |
| I-10 | No write action (POST, PATCH) may be treated as an optimistic local update. The game state changes only after a successful bridge response. |
| I-11 | No bridge call may be issued to endpoints outside the vertical slice surface defined in Section 3 until INIT-0090 is proven. |
| I-12 | The bridge MUST be fully stubable in test mode. Any call that cannot be stubbed is a bridge design error. |

---

## 9. Scope boundary — deferred screens

The following screens and their backend mappings are explicitly outside this contract.

| Screen | Deferred until |
|--------|----------------|
| Carte (map) | INIT-0090 proven; endpoint design TBD |
| Arène (competitive/ranking) | INIT-0090 proven; backend capability TBD |
| Laboratoire (experiments/LLM tools) | INIT-0090 proven; endpoint design TBD |
| Profil (player profile card) | Depends on INIT-0091 resource definition |
| Agent Base | Locked out until phase 10 vertical slice fully proven |

No bridge endpoint, view model, or call shall be added for these screens before INIT-0090
confirms the vertical slice is working end-to-end.

---

## 10. Relation to constraint guards

| Guard | How this contract satisfies it |
|-------|-------------------------------|
| INIT-0090 (vertical slice gate) | Bridge covers exactly QG/Quêtes/Forge/Campagnes/Journal. Fallback rules ensure none of these five screens can enter an unrecoverable state. |
| INIT-0092 (product lexicon) | View model field names use game aliases (Section 4). Player-facing copy is scene-layer responsibility; the bridge never produces it. |
| INIT-0094 (screen interaction contract) | Every screen has loading/empty/error/success states enabled by the failure taxonomy and fallback rules (Section 6). The bridge returns enough state information for scenes to implement all four states. |
| INIT-0096 (backend-to-fiction mapping) | `api_client.gd` is the sole translation point. Every visible game element is traceable to a concrete backend endpoint listed in Section 3. Nothing is invented outside a real backend capability. |

---

## Next

INIT-0084-C: honest local launch path — how the game is launched locally,
what the launcher must do before the game loop starts, and what remains deferred.
