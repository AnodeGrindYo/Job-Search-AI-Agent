# Demo UI/UX operational backlog

## Purpose

This document is the UI/UX refinement layer for the `demo/index.html` versus API parity backlog. It does not replace the API gap audit in `20_demo_html_api_gap_backlog.md`; it turns those gaps into interface behavior that can be implemented and tested without letting the demo become misleading.

## Design diagnosis

The demo currently has strong narrative value but weaker operational credibility. It shows a system that appears advanced, while several visible actions are either frontend-only, partially wired, or not clearly distinguishable from real backend state.

The target experience is an operator-grade demo for an agentic job-search system:

1. The operator knows whether the system is connected.
2. The operator knows what data is backend-confirmed, stale, generated, persisted, failed or missing.
3. The operator commands campaigns and batches, not individual manual applications by default.
4. The operator can inspect exceptions and proof.
5. The operator can trigger dangerous or external actions only through explicit preflight and consent.

## Global UI principles

### 1. State before action

Every major panel must answer what is true now before offering controls. Examples:

- API connected or offline?
- Workflow running or idle?
- CV imported or only previewed?
- Letter generated or persisted?
- Application dry-run passed or blocked?
- Intelligence fresh or stale?

### 2. One primary CTA per panel

Each screen region should have one obvious next action. Secondary actions can exist, but dangerous actions must be visually secondary and gated.

### 3. Batch-first, exception-driven

FastJobCrawler is not a manual job-board UI. The normal path is campaign/batch automation. Manual detail views exist for inspection, debugging and exceptions.

### 4. Honest labels

The UI must explicitly label:

- `missing backend artifact`
- `backend unavailable`
- `backend persisted`
- `local-only`
- `dry-run`
- `real external action`
- `stale`
- `partial`
- `failed`

### 5. Progressive disclosure

Show the simple operational message first. Keep raw payloads, IDs and stack/error details in a debug drawer or expandable detail sections.

## Recommended navigation model

### Top-level surfaces

1. **Overview**
   - connection state
   - workflow state
   - campaign summary
   - last run and last error
   - proof counters

2. **Profile & CV**
   - CV upload
   - extraction review
   - profile persistence
   - qualification readiness

3. **Command center**
   - game facade commands where available
   - workflow diagnostics
   - run history
   - live event log

4. **Opportunities**
   - openings table
   - applications table
   - details and batch artifact states

5. **Artifacts & Sendability**
   - CVs
   - letters
   - PDFs
   - dry-run send
   - blockers
   - consent and real send

6. **Market map**
   - companies
   - company intelligence
   - sources
   - source candidates
   - discovery coverage

7. **Proof & Integrations**
   - master tracker
   - proof pack
   - exports
   - GitHub skills
   - forms
   - Sheets sync

8. **Interview & Learning**
   - upcoming interviews
   - simulation
   - feedback log
   - learning summary

## Critical user journeys

### Journey A - Open demo on phone through Cloudflare

- Page loads.
- Connection chip shows API and WS status.
- If mixed content or wrong origin is detected, the UI explains it and offers the current base URL/override state.
- Operator can retry health check without refreshing.

Covered by: `INIT-0113`.

### Journey B - Upload a CV and know what happened

- User drops a CV.
- UI shows upload accepted.
- UI shows extracted text/structured fields.
- UI distinguishes preview-only from saved profile.
- User reviews and saves/overwrites deliberately.
- UI refreshes from backend and shows readiness gaps.

Covered by: `INIT-0114`.

### Journey C - Run the system and see proof

- Operator sees workflow idle/running/degraded.
- Operator starts or runs a step.
- UI shows the running state and eventual result.
- Run history and linked artifacts prove what changed.

Covered by: `INIT-0115`, `INIT-0122`, `INIT-0123`.

### Journey D - Generate real application artifacts

- Operator selects a batch or opening.
- System creates/reuses application records.
- CV and letter generation are requested through backend.
- UI shows artifact lifecycle states.
- PDFs are downloadable through backend routes.

Covered by: `INIT-0116`.

### Journey E - Apply safely

- Operator sees readiness and blockers.
- Primary action runs dry-run/preflight.
- Real send is disabled until consent/readiness pass.
- Confirmation modal explains external effect.
- UI refreshes application state and logs result.

Covered by: `INIT-0117`.

### Journey F - Inspect at scale

- Operator filters openings/applications.
- Uses detail drawer without losing table context.
- Edits status or opens artifacts.
- Empty/filter/error states are explicit.

Covered by: `INIT-0118`.

### Journey G - Improve market coverage

- Operator sees source health and coverage.
- Reviews candidate sources.
- Promotes or rejects sources.
- Runs bounded discovery/crawl actions.
- Partial failures remain visible.

Covered by: `INIT-0119`, `INIT-0120`.

### Journey H - Prove and export work

- Operator generates master tracker/proof pack.
- Downloads exports.
- Syncs Sheets only after explicit external-write acknowledgement.
- GitHub skills and forms are grouped by intent, not scattered.

Covered by: `INIT-0121`.

### Journey I - Learn after outcomes

- Operator sees upcoming interview context.
- Prepares with company brief and salary prep.
- Runs simulation.
- Records feedback.
- Learning summary updates.

Covered by: `INIT-0124`.

## Per-panel state checklist

Each new or modified panel should define at least these states:

- loading
- empty
- ready
- partial
- degraded
- error
- stale
- missing-backend-data, when a required backend artifact does not exist

Each action should define:

- required backend endpoint
- expected success state
- expected failure state
- whether it writes local DB
- whether it writes externally
- whether it needs consent
- what panel refreshes after completion

## Copy rules

- Never say `applied`, `sent`, `synced`, `generated`, `persisted`, or `downloadable` unless the backend confirms it.
- Use `dry-run passed` rather than `ready to send` if only preflight passed.
- Do not use browser-generated substitute content for operational artifacts; show `missing backend artifact`, `generation required`, or `backend unavailable`, then offer the real backend action.
- Use `blocked` with reasons instead of vague `not ready`.
- Use `stale` for old intelligence rather than hiding it.

## Implementation sequencing

The best implementation path is:

1. Connection/debug shell: `INIT-0113`.
2. CV/profile trust path: `INIT-0114`.
3. Workflow state and run proof: `INIT-0115`.
4. Artifact factory: `INIT-0116`.
5. Sendability and consent: `INIT-0117`.
6. Data inspection tables: `INIT-0118`.
7. Market/source coverage: `INIT-0119`, `INIT-0120`.
8. Proof, integrations and event stream: `INIT-0121`, `INIT-0122`.
9. Product-facing game facade and learning loop: `INIT-0123`, `INIT-0124`.

## Validation

This is a design/tracking patch. After applying it:

```powershell
python scripts/validate_tracking_governance.py
```

When implementing, run the targeted tests for touched route families and finish with:

```powershell
python dev.py validate
```
