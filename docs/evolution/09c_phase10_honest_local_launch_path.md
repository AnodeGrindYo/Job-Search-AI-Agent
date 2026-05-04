# 09c — Phase 10 : Honest Local Launch Path (INIT-0084-C)

## Status

| Field | Value |
|-------|-------|
| Item | INIT-0084-C |
| Status | FINAL |
| Produced | 2026-05-02 |
| Historical branch at time of writing | feature/init-0042-universal-onboarding (read-only history; do not reuse for new work) |
| Depends on | 09a_phase10_topology_and_ownership_contract.md |
| Depends on | 09b_phase10_http_bridge_contract.md |

---

## Scope

This document defines the honest local launch path for the phase 10 vertical slice during
development on Windows. It covers:

- what exists today and how it actually starts
- the required startup sequence
- local preconditions
- how the Godot shell detects the backend
- the four startup states and their behavioral consequences
- what modes are available (connected, degraded, stub/test)
- what is permitted and what is forbidden at this phase
- what is explicitly not yet promised to the developer

It does **not** produce scripts, GDScript code, or shell launchers. Those are EVO-0050 scope.
It does **not** invent a "one-click magic" workflow that does not yet exist.

---

## 1. What exists today

### Python backend

The FastAPI backend exists and runs. It is started with:

```powershell
.\.venv\Scripts\python.exe dev.py serve
```

This command:
1. Builds the React UI bundle under `ui/dist/` (if `ui/package.json` exists)
2. Bootstraps the SQLite database under `var/` (if not already initialized)
3. Starts uvicorn at `http://127.0.0.1:8420` (default)

The `--port` and `--host` arguments override the defaults:

```powershell
.\.venv\Scripts\python.exe dev.py serve --port 8420 --host 127.0.0.1
```

The backend is ready when uvicorn prints its startup banner and the health probe responds.

### Health endpoint

The health endpoint is at:

```
GET http://127.0.0.1:8420/api/v1/health
```

It returns `{"status": "ok"}` when the backend is running normally.

> **Note — discrepancy with 09b**: The bridge contract (09b) states `GET /health` and port
> `8000` as defaults. Both are incorrect relative to the actual backend implementation.
> The actual path is `GET /api/v1/health` (health router is included inside the `/api/v1`
> prefix group). The actual default port is `8420`, not `8000`.
>
> When `api_client.gd` is implemented (EVO-0050), it must use:
> - base URL: `http://127.0.0.1:8420` (configurable, default `8420`)
> - health probe: `GET /api/v1/health`
>
> The port `8000` reference in 09b is a documentation error that must be corrected before
> any GDScript implementation reads it. This is the correction.

### Godot game project

The `game/` directory **does not yet exist**. The Godot 4 project has not been scaffolded.
This is EVO-0050 work. No Godot launch path exists until EVO-0050 creates `game/project.godot`.

### No unified launcher

There is no single script that starts both the backend and the Godot editor simultaneously.
This is intentional at this phase: a "one-click" launcher would obscure independent failure
modes and make debugging harder during initial development.

---

## 2. Required startup sequence

When the `game/` project exists (post EVO-0050), the local development launch sequence is:

### Step 1 — Start the Python backend

```powershell
# From the repository root, with .venv active
.\.venv\Scripts\python.exe dev.py serve
```

Expected output: uvicorn startup banner, e.g.:
```
INFO:     Started server process [XXXX]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8420 (Press CTRL+C to quit)
```

Wait for the startup-complete line before starting the game.

### Step 2 — Verify the backend is responding

Optional but recommended for the first session of the day:

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8420/api/v1/health" -UseBasicParsing
```

Expected response: `{"status":"ok"}` with HTTP 200.

### Step 3 — Open the Godot project

Open the Godot 4 editor and load `game/project.godot`.
Run the game from the editor (`F5`) or from an exported binary (if packaged).

The game starts in `app_runtime.gd` bootstrap mode.

### Separate terminal windows

Backend and game are started in **separate terminal sessions**. This is the expected and only
supported local dev model at this phase. There is no supervisor process, no process manager,
and no shared launcher.

---

## 3. Local preconditions

Before starting the backend, the following must be true:

| Precondition | How to satisfy it |
|---|---|
| `.venv` exists at repo root | `python -m venv .venv` then `python dev.py install` |
| SQLite database initialized | Automatic on first `python dev.py serve` via bootstrap |
| Port 8420 is free | Check with `netstat -ano | findstr :8420`; kill any occupant |
| No other `dev.py serve` instance running | Check Task Manager or `Get-Process python` |
| Godot 4 installed on the host | Installed separately; not managed by `dev.py` |
| `game/project.godot` exists | Only after EVO-0050 scaffolding |

Godot 4 is **not managed** by `dev.py`. It is a separate installation on the developer
workstation. `dev.py` has no knowledge of Godot's location or version.

---

## 4. How the Godot shell detects the backend

`app_runtime.gd` owns the bootstrap sequence. During startup it:

1. Reads the configured bridge base URL (default: `http://127.0.0.1:8420`)
2. Issues a health probe: `GET /api/v1/health`
3. Waits up to the configured health timeout (default: 3 seconds)
4. Based on the probe result, transitions to one of the four startup states (Section 5)

The base URL is stored as a `ProjectSettings` key or an editable constant in
`api_client.gd`, allowing it to be overridden without modifying production code.
The probe result is emitted via `event_hub.gd` as an `engine_status_changed` signal
so all autoloads and scene controllers receive it simultaneously.

The game loop only starts after `app_runtime.gd` completes the bootstrap sequence —
regardless of the probe outcome (see Section 5).

---

## 5. Startup states

### State A — Backend ready

**Condition**: `GET /api/v1/health` returns `{"status": "ok"}` within the health timeout.

**`app_runtime.gd` behavior**:
- Sets internal flag: `backend_available = true`
- Emits `engine_status_changed(AVAILABLE)` via `event_hub.gd`
- Signals bootstrap complete
- `screen_router.gd` loads the initial scene (QG)

**`api_client.gd` behavior**: full operation, all bridge calls enabled.

**Player experience**: normal game loop; all five vertical slice screens navigable.

---

### State B — Backend absent (connection refused)

**Condition**: The TCP connection to port 8420 is refused (backend not started or crashed).

**`app_runtime.gd` behavior**:
- Sets `backend_available = false`
- Emits `engine_status_changed(UNAVAILABLE)`
- Signals bootstrap complete — game loop proceeds in degraded mode
- `screen_router.gd` loads QG in degraded mode

**`api_client.gd` behavior**: all calls return `BridgeError { kind: BACKEND_UNAVAILABLE }`
immediately without attempting the full request. No retry loop.

**Player experience**: QG shows zeroed metrics and an offline notice. Navigation between all
five screens remains fully functional. All write actions (generate, create, update) are
disabled. Read-only views show empty states with a manual refresh affordance.

The backend-absent state is **not a crash** — it is a designed degraded mode. The game must
remain fully navigable in this state.

---

### State C — Backend slow (health timeout exceeded)

**Condition**: The TCP connection to port 8420 is accepted but no HTTP response arrives
within the health timeout (3 seconds).

**`app_runtime.gd` behavior**:
- Sets `backend_available = false` (timeout = unavailable for startup purposes)
- Emits `engine_status_changed(UNAVAILABLE)`
- Signals bootstrap complete — game loop proceeds in degraded mode

**`api_client.gd` behavior**: identical to State B for individual calls (Class 2 error:
TIMEOUT). Data calls from the game use the per-call timeout (default: 8 seconds) and
return `BridgeError { kind: TIMEOUT }` if exceeded.

**Player experience**: identical to State B while timeout persists. If the backend catches up
later, `app_runtime.gd`'s background health probe (every ~10 seconds while unavailable) will
detect recovery and fire `engine_status_changed(AVAILABLE)`, re-enabling bridge calls.

---

### State D — Wrong port / wrong host

**Condition**: The game is configured with a base URL that does not match the running backend
(e.g. `http://127.0.0.1:8000` when the backend is on `8420`).

**`app_runtime.gd` behavior**: identical to State B (connection refused on the wrong port is
indistinguishable from backend absent at the TCP level).

**Developer diagnosis**: Check the configured base URL constant in `api_client.gd` and
compare it to the uvicorn startup banner in the backend terminal.

**Important**: This state is not surfaced to the player with a "wrong port" message.
From the player's perspective it is identical to backend absent. The developer must check
terminal output.

There is no automatic port discovery. The port is a static configuration constant.

---

## 6. Operating modes

### Mode 1 — Connected (normal)

Backend is running and responding. All bridge calls are enabled. This is the only mode where
the game presents live data.

### Mode 2 — Degraded (backend absent or timed out)

Backend is not responding. The game is fully navigable. All write actions are disabled.
Read-only views show empty states or last-loaded cache (if any). This mode must be
indistinguishable from "the player hasn't done anything yet" — not an error screen.

This mode requires no developer action beyond noting that the backend must be started
to see live data.

### Mode 3 — Stub / test mode

`visual_test_harness.gd` activates test mode. `api_client.gd` returns pre-loaded stub view
models from the stub registry without issuing HTTP calls (as defined in 09b Section 7).

Stub mode is for deterministic visual tests and replay-based development. It is activated
explicitly — it is never the default.

Stub mode does **not** require the Python backend to be running. It is a fully offline
operating mode for controlled test execution.

---

## 7. What is permitted at this phase

- Starting the Python backend with `python dev.py serve` and running the Godot project
  in two separate terminal/window sessions.
- Overriding the default port with `--port` on `dev.py serve` and updating the matching
  constant in `api_client.gd`.
- Running the game in stub mode via `visual_test_harness.gd` without the backend.
- Developing individual scene scripts against stub view models before the backend endpoint
  for that screen is complete.
- Hardcoding the base URL as a `ProjectSettings` key or a constant in `api_client.gd` for
  the development phase. A runtime-configurable approach is deferred.

---

## 8. What is forbidden at this phase

| Forbidden | Reason |
|-----------|--------|
| Shipping a "one-click launcher" that hides backend errors | Anti-slop: every failure mode must remain visible to the developer at this phase |
| Auto-detecting the backend port by scanning | Fragile; obscures misconfiguration |
| Starting the backend from within Godot (subprocess call) | Ownership violation: `app_runtime.gd` owns lifecycle detection, not process spawning |
| Claiming "backend optional" without a true degraded-mode implementation | The degraded mode must be implemented honestly; silent failure is not degraded mode |
| Using Docker, docker-compose, or any container layer | Not required for local single-dev workstation workflow at this phase |
| Requiring a .env file, config file, or settings UI before the game launches | All configuration is constants at this phase; runtime config UI is deferred |
| Running the Godot project as the primary shell before `game/` exists | The scaffold (EVO-0050) must be completed first |

---

## 9. What is not yet promised

The following are **not available** at the conclusion of INIT-0084-C:

| Not yet available | Deferred to |
|---|---|
| `game/` directory and `project.godot` | EVO-0050 (Godot scaffold) |
| GDScript implementation of `api_client.gd` | EVO-0050 |
| Any Godot scene script | EVO-0050 and downstream items |
| Automated startup health check in CI | Post INIT-0090 gate validation |
| A packaged/exported Godot binary | Post vertical slice proof |
| A single-command launcher that starts both backend and game | Deferred, intentionally; not a priority before INIT-0090 is proven |
| Runtime port configuration via UI | Deferred until post-INIT-0090 |
| HTTPS on loopback | Explicitly out of scope for local dev (see 09b invariant) |
| Mobile companion launch integration | Locked until INIT-0072 scope is resolved |
| Multi-user or networked backend | Out of scope for all of phase 10 |

---

## 10. Minimal Windows dev procedure (as of INIT-0084-C)

This is the shortest reproducible path for a developer starting fresh on this workstation.

### One-time setup

```powershell
# Clone the repo (already done for this workstation)
# Create and install:
python -m venv .venv
.\.venv\Scripts\python.exe dev.py install
.\.venv\Scripts\python.exe dev.py bootstrap
# Install Godot 4 manually from https://godotengine.org/download (not managed by dev.py)
```

### Per-session launch (once game/ exists post EVO-0050)

**Terminal 1 — backend:**
```powershell
cd C:\PERSO\FASTJOBCRAWLER
.\.venv\Scripts\python.exe dev.py serve
# Wait for: "Application startup complete."
```

**Terminal 2 — game (or Godot editor UI):**
```powershell
# Open Godot 4, load game/project.godot, press F5
# Or run an exported binary from game/export/
```

That is the complete local launch procedure. There is nothing else.

### Verifying the backend manually

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8420/api/v1/health" -UseBasicParsing
# Expected: StatusCode 200, Content: {"status":"ok"}
```

---

## 11. Corrections to prior contracts

| Location | Prior text | Correction |
|---|---|---|
| 09b Section 2 (Transport) | "Port: configured at game launch (default `8000`)" | Actual default is **`8420`** (set in `src/app/server/config.py` and `dev.py`) |
| 09b Section 2 (Heartbeat) | "Health probe: `GET /health`" | Actual path is **`GET /api/v1/health`** (health router is included under the `/api/v1` prefix) |

These corrections are factual; they do not change the behavioral rules in 09b.
Any GDScript implementation reading 09b must apply these corrections from 09c.

---

## 12. Next

INIT-0084 is complete. The three contracts (09a topology, 09b bridge, 09c launch) provide
the minimum durable foundation for EVO-0050 (Godot 4 scaffold).

Before any game scene implementation begins, the constraint-guard chain must be executed:
INIT-0085 → INIT-0086 → INIT-0087 → INIT-0088 → INIT-0089 → INIT-0092 → INIT-0093 →
INIT-0094 → INIT-0096 → INIT-0091 → INIT-0090 → INIT-0095 → INIT-0097.

The INIT-0090 vertical slice gate must pass before any scene outside
QG/Quêtes/Forge/Campagnes/Journal is implemented.
