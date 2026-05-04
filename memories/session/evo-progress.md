# Evolution Progress Memory

## Current state
- Current execution item: INIT-0100-A tracking authority and branch governance repair
- Allowed execution branch: fix/init-0100-tracking-and-branch-governance-repair
- Current phase: support / governance cleanup (phase 10 remains frozen)
- Historical branch to keep read-only: feature/init-0042-universal-onboarding

## What is done
- EVO-0025 is DONE: candidate letter generation is wired into the pipeline and persists `cover_letter_body`.
- EVO-0026 is DONE as an email-only phase-6 implementation with dispatcher, bounded queue, injected SMTP transport, idempotence, DB send tracking, and the `auto_apply` worker step.
- EVO-0027 is DONE: follow-up API/scheduler/generator plus passive IMAP response detection and deterministic escalation are implemented and validated.
- INIT-0099 is DONE: REST endpoint `POST /api/v1/applications/{id}/send` exists for bounded manual sending.
- Phase 10 design contracts remain useful planning inputs, but the Godot implementation chain is still frozen.

## What remains
- Repair the tracking authority so agents stop inferring work from phase order or historical docs.
- Remove duplicate tracker aliases for EVO-0006, EVO-0007, and EVO-0028.
- Document legacy branch collisions and forbid new work on historical parking branches.
- Keep the remaining game de-freeze gate explicit: at least one real application send traced in the local DB.

## Blockers
- Historical documents and memory snapshots still point to old phase-10 support slices as if they were the next executable work.
- The repository still contains legacy branch collisions (`INIT-0042`, `INIT-0072`, `INIT-0026`) that must be treated as historical exceptions only.

## Next prompt
- Execute `INIT-0100-A`: repair execution authority, branch governance, duplicate tracker ids, and repo-native governance validation.

## Validation snapshot
- Last full repository validation recorded in tracking before this governance repair proposal: `python dev.py validate` -> 2197 tests OK + UI bundle build OK + smoke check OK.
