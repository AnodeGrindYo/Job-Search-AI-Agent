# EVO-0048 - Mobile control surfaces

## Metadata
- Status: PLANNED
- Phase: 10
- Branch: -
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/08_prompt_catalog.md, mobile/android-shell.json, mobile/iphone-shell.json

## Scope
- Define and later implement the Android/iPhone monitoring and bounded-control surfaces for the desktop host.
- Cover the screen inventory explicitly: dashboard, applications, CV documents, interview prep, activity/notifications, model center, remote control, and security/pairing entry points.
- Keep the mobile apps aligned with the desktop host UI and the existing REST/WebSocket contracts.
- Make offline, acknowledgement, retry, and stale-state behavior explicit rather than implicit.
- Keep the first executable slice read-first until `EVO-0049` closes the security contract for sensitive remote commands.

## Out of scope
- No local mobile source of truth.
- No iPhone-local Ollama execution claim.
- No write-capable remote control beyond explicit low-risk bounded contracts before `EVO-0049`.
- No bypass of the desktop host for core orchestration or model management.

## Acceptance criteria
- [ ] A dedicated tracker exists before execution starts.
- [ ] Slice A defines the mobile screen inventory and the exact REST/WebSocket contract reuse from the desktop host.
- [ ] Slice A defines offline, acknowledgement, retry, and stale-data expectations for each control surface.
- [ ] Slice B keeps the first implementation slice read-first unless `EVO-0049` is already complete.
- [ ] Slice C validates, tracks, commits, pushes, and confirms CI on the final branch HEAD.

## Prompt slices
- A: inspect the existing Android/iPhone shell contracts and desktop host surfaces, then define the concrete mobile screen map and contract reuse matrix.
- B: implement only the bounded read-first or low-risk control surfaces allowed by the inspected contracts, without widening security claims.
- C: run the relevant `unittest` scope plus `python dev.py validate`, update tracking, commit, push, and confirm GitHub Actions.

## Work log
### Session 2026-04-28 22:00
- Tracker initialized from `INIT-0073` so mobile-to-desktop control is now a real tracked future item instead of an informal planning note.

## Verification notes
- Pending.

## Follow-up notes
- Keep Android and iPhone screen parity explicit where useful, but document any platform-specific divergence instead of hiding it.
- If push-driven activity or notification state becomes necessary before remote control, open a bounded support item rather than silently expanding the control surface.
