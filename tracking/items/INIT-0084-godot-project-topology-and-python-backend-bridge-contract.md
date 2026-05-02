# INIT-0084 - Godot project topology and Python backend bridge contract

## Metadata
- Status: DONE
- Phase: support
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/12_phase10_visual_gameplay_validation.md, docs/development.md
- Depends on: INIT-0083

## Scope
- define the future `game/` project topology, autoload split, bridge adapters, local launcher path, and fallback rules

## Out of scope
- product game screens, asset production, or mobile companion execution

## Acceptance criteria
- the `game/` topology is defined concretely enough to scaffold
- the local backend bridge rules and honest launcher expectations are explicit
- the item maps runtime ownership clearly enough for downstream scene items

## Prompt slices
### A - topology and ownership — DONE 2026-05-02
Lock the folder topology, autoload responsibilities, and ownership of shell/runtime/bridge concerns.
Output: `docs/evolution/09a_phase10_topology_and_ownership_contract.md`
- `game/` folder topology with annotated ownership
- all six autoloads defined with single responsibility, invariants, and explicit forbidden behaviors
- layer ownership map table
- ownership boundary anti-patterns
- vertical slice topology scope (QG → Quêtes → Forge → Campagnes → Journal are the only navigable scenes until INIT-0090 is satisfied; `agent_base/` explicitly locked out)
- interim honest launcher expectations (detailed bridge/launcher contract deferred to B and C)

### B - bridge contract — DONE 2026-05-02
Define the local HTTP bridge and visible failure/fallback behavior.
Output: `docs/evolution/09b_phase10_http_bridge_contract.md`
- Bridge role and invariants (api_client.gd as sole HTTP boundary)
- Transport and protocol (HTTP loopback, /api/v1 prefix, heartbeat)
- Endpoint surface for vertical slice (QG, Quêtes, Forge, Campagnes, Journal)
- View model transformation rules (5 rules: no backend field names, status aliases, pagination abstraction, safe defaults, score normalization)
- Failure taxonomy (5 classes: backend unavailable, timeout, invalid payload, backend error, version mismatch)
- Fallback behavior per screen and per failure class
- Bridge stub contract for test mode (visual_test_harness integration)
- 12 explicit interdictions
- Scope boundary for deferred screens
- Relation to constraint guards (INIT-0090, INIT-0092, INIT-0094, INIT-0096)

### C - launcher and follow-up gates — DONE 2026-05-02
Define the honest local launch path and what is still deferred.
Output: `docs/evolution/09c_phase10_honest_local_launch_path.md`
- Real backend launch: `python dev.py serve` → `http://127.0.0.1:8420` (default)
- Correct health probe path: `GET /api/v1/health` (not `GET /health` as stated in 09b — correction documented)
- Port discrepancy 09b→09c: 09b states port `8000`, real default is `8420` — correction formally recorded in 09c Section 11
- Required startup sequence (two-terminal model: backend first, then Godot)
- Local preconditions table (venv, bootstrap, port free, Godot installed)
- How `app_runtime.gd` detects the backend (health probe, timeout, event_hub signal)
- Four startup states: ready, absent, slow, wrong config
- Three operating modes: connected, degraded, stub/test
- Explicit permitted and forbidden behaviors table
- Explicit deferred features table
- Honest Windows dev procedure (one-time setup + per-session launch)
- Corrections table for 09b errors
- Honest statement: `game/` directory does not exist yet (EVO-0050 scope)

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- 2026-05-02: INIT-0084-A executed. Topology, autoload ownership, layer map, and boundary rules locked in `docs/evolution/09a_phase10_topology_and_ownership_contract.md`. Respects constraints from INIT-0090 (vertical slice gate), INIT-0091 (resource derivation rule), INIT-0092 (no backend jargon in view models), INIT-0094 (state handling in scene controllers), INIT-0096 (bridge as sole translation point). INIT-0084-B and INIT-0084-C remain to execute.
- 2026-05-02: INIT-0084-B executed. HTTP bridge contract locked in `docs/evolution/09b_phase10_http_bridge_contract.md`. Bridge role, transport, 5-screen endpoint surface, view model transformation rules (5 rules), failure taxonomy (5 classes), per-screen fallback behaviors, bridge stub contract for test mode, 12 interdictions, deferred screen scope boundary, and constraint guard mapping all documented. Grounded in actual backend endpoints from `src/app/server/routes/`. INIT-0084-C remains to execute.

- 2026-05-02: INIT-0084-C executed. Honest local launch path locked in `docs/evolution/09c_phase10_honest_local_launch_path.md`. Real backend port (8420), real health probe path (/api/v1/health), four startup states, three operating modes, preconditions, permitted/forbidden table, deferred features table, and Windows dev procedure all documented. Two factual errors in 09b corrected in 09c Section 11. Explicit statement that `game/` directory does not exist yet and Godot launch is a contractual spec for EVO-0050. INIT-0084 fully complete.

## Verification notes
- Topology contract present at `docs/evolution/09a_phase10_topology_and_ownership_contract.md`: OK
- Autoload invariants documented for all 6 autoloads: OK
- Vertical slice scope boundary explicit: OK
- agent_base lock-out rule recorded: OK
- HTTP bridge contract present at `docs/evolution/09b_phase10_http_bridge_contract.md`: OK
- Bridge covers exactly 5 screens (QG/Quêtes/Forge/Campagnes/Journal): OK
- All 5 failure classes documented with per-screen fallback: OK
- 12 explicit interdictions recorded: OK
- Bridge stub contract for visual_test_harness test mode documented: OK
- Launch path contract present at `docs/evolution/09c_phase10_honest_local_launch_path.md`: OK
- Real backend default port (8420) documented and verified against `dev.py` and `src/app/server/config.py`: OK
- Real health probe path (`/api/v1/health`) documented and verified against `src/app/server/routes/__init__.py`: OK
- 09b port and path errors formally corrected in 09c Section 11: OK
- Four startup states (ready, absent, slow, wrong config) documented: OK
- Three operating modes (connected, degraded, stub) documented: OK
- Honest statement that `game/` does not exist yet: OK
- Windows per-session dev procedure documented: OK
- No product tests required for this documentation-only slice.

## Follow-up notes
- INIT-0084 complete. All three contracts (09a, 09b, 09c) form the minimal foundation for EVO-0050.
- EVO-0050 must read 09c Section 11 corrections before implementing `api_client.gd`.
- When `game/` is scaffolded, the port constant in `api_client.gd` must be set to 8420 (not 8000).
- INIT-0085 is the next prompt.
