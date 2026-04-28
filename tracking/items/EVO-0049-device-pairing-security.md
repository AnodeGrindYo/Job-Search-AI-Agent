# EVO-0049 - Device pairing and remote command security

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/08_prompt_catalog.md

## Scope
- Define and later implement the full trust boundary for mobile-to-desktop remote commands.
- Cover pairing, authentication, authorization, revocation, audit logging, replay protection, idempotence, acknowledgement, and retry semantics.
- Make sensitive command categories explicit and testable.
- Ensure the desktop host can reject, log, and explain remote command handling decisions.
- Treat remote command security as a first-class backend contract, not as a UI-only concern.

## Out of scope
- No fake security based on a static token copied into mobile local storage.
- No widening of write-capable mobile control until this item closes its contract.
- No silent fallback from secure pairing to unauthenticated LAN control.
- No cloud multi-user auth scope here; broader auth/account work belongs to `EVO-0043`.

## Acceptance criteria
- [ ] A dedicated tracker exists before execution starts.
- [ ] Slice A defines the pairing state machine, trust material, revocation path, and remote command categories.
- [ ] Slice A defines audit and replay-protection expectations for every write-capable command class.
- [ ] Slice B implements only bounded backend/mobile security slices that can be tested end to end.
- [ ] Slice C validates, tracks, commits, pushes, and confirms CI on the final branch HEAD.

## Prompt slices
- A: inspect the existing mobile contracts and desktop control assumptions, then define the exact pairing/authz/audit/idempotence contract for remote commands.
- B: implement only the bounded secure-remote-control primitives covered by those contracts, with explicit rejection and audit paths.
- C: run the relevant `unittest` scope plus `python dev.py validate`, update tracking, commit, push, and confirm GitHub Actions.

## Work log
### Session 2026-04-28 22:00
- Tracker initialized from `INIT-0073` so the mobile remote-command trust boundary is now a concrete tracked item rather than an informal warning in planning text.

## Verification notes
- Pending.

## Follow-up notes
- `EVO-0048` must not claim secure write-capable remote control until `EVO-0049` is complete.
- If local-network discovery or QR-based pairing becomes necessary, keep it additive and explicitly documented rather than implicit inside UI flows.
