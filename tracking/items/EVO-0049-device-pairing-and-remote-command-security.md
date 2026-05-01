# EVO-0049 - Device pairing and remote command security

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/05_implementation_roadmap.md, docs/evolution/09_phase10_godot_game_architecture.md, docs/evolution/12_phase10_visual_gameplay_validation.md
- Depends on: EVO-0046, EVO-0048

## Scope
- pairing, auth, audit, replay protection, revocation, ack/retry, and command traceability for sensitive remote control

## Out of scope
- hand-wavy token-only security

## Acceptance criteria
- write-capable remote control cannot be claimed without this item
- pairing and revocation are explicit
- traceability/audit requirements are explicit

## Prompt slices
### A - security contract
Define pairing, auth, revocation, and replay protection.

### B - command lifecycle
Define ack, retry, idempotence, and audit trail contracts.

### C - tracking close
Close with explicit downstream mobile implications.

## Work log
- Tracking item created as part of the phase 10 corrective patch.
- Detailed implementation work has not started yet unless explicitly noted later.

## Verification notes
- Tracking-only until security implementation starts.

## Follow-up notes
- Must precede any strong mobile-control claims.
